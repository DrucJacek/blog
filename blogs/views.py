import hashlib

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .models import Blog, BlogReaction, Comment, CommentReaction, Tag
from .serializers import (
    BlogSerializer,
    CommentCreateSerializer,
    ReactionInputSerializer,
    TagSerializer,
)


def get_client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def get_voter_key(request) -> str:
    ip = get_client_ip(request)
    raw = f"{settings.SECRET_KEY}:{ip}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class CommentCreateThrottle(AnonRateThrottle):
    scope = "comments"


class ReactionThrottle(AnonRateThrottle):
    scope = "reactions"


class BlogViewSet(viewsets.ModelViewSet):
    queryset = Blog.objects.all()
    serializer_class = BlogSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


def _count_reactions(reactions, voter_key: str) -> tuple[int, int, int]:
    likes = 0
    dislikes = 0
    user_reaction = 0
    for reaction in reactions:
        if reaction.value == 1:
            likes += 1
        elif reaction.value == -1:
            dislikes += 1
        if reaction.voter_key == voter_key:
            user_reaction = reaction.value
    return likes, dislikes, user_reaction


class BlogInteractionsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, blog_id: int):
        blog = get_object_or_404(Blog, pk=blog_id)
        voter_key = get_voter_key(request)

        blog_reactions = list(BlogReaction.objects.filter(blog=blog))
        blog_likes, blog_dislikes, blog_user_reaction = _count_reactions(
            blog_reactions, voter_key
        )

        comments = list(Comment.objects.filter(blog=blog).order_by("created_at", "id"))
        comment_reactions = CommentReaction.objects.filter(comment__blog=blog)

        reactions_by_comment: dict[int, list[CommentReaction]] = {}
        for reaction in comment_reactions:
            reactions_by_comment.setdefault(reaction.comment_id, []).append(reaction)

        nodes: dict[int, dict] = {}
        roots: list[dict] = []

        for comment in comments:
            likes, dislikes, user_reaction = _count_reactions(
                reactions_by_comment.get(comment.id, []), voter_key
            )
            nodes[comment.id] = {
                "id": comment.id,
                "parent": comment.parent_id,
                "author_name": comment.author_name,
                "content": comment.content,
                "created_at": comment.created_at.isoformat(),
                "likes": likes,
                "dislikes": dislikes,
                "user_reaction": user_reaction,
                "replies": [],
            }

        for comment in comments:
            node = nodes[comment.id]
            if comment.parent_id and comment.parent_id in nodes:
                nodes[comment.parent_id]["replies"].append(node)
            else:
                roots.append(node)

        roots.reverse()

        return Response(
            {
                "blog_id": blog.id,
                "likes": blog_likes,
                "dislikes": blog_dislikes,
                "user_reaction": blog_user_reaction,
                "comments_count": len(comments),
                "comments": roots,
            }
        )


class BlogCommentCreateView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [CommentCreateThrottle]

    def post(self, request, blog_id: int):
        blog = get_object_or_404(Blog, pk=blog_id)
        serializer = CommentCreateSerializer(
            data=request.data,
            context={"blog": blog},
        )
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(blog=blog)

        return Response(
            {
                "id": comment.id,
                "parent": comment.parent_id,
                "author_name": comment.author_name,
                "content": comment.content,
                "created_at": comment.created_at.isoformat(),
                "likes": 0,
                "dislikes": 0,
                "user_reaction": 0,
                "replies": [],
            },
            status=status.HTTP_201_CREATED,
        )


class BlogReactionToggleView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ReactionThrottle]

    def post(self, request, blog_id: int):
        blog = get_object_or_404(Blog, pk=blog_id)
        serializer = ReactionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        value = serializer.validated_data["value"]

        voter_key = get_voter_key(request)
        existing = BlogReaction.objects.filter(blog=blog, voter_key=voter_key).first()

        if existing is None:
            BlogReaction.objects.create(blog=blog, voter_key=voter_key, value=value)
        elif existing.value == value:
            existing.delete()
        else:
            existing.value = value
            existing.save(update_fields=["value"])

        reactions = list(BlogReaction.objects.filter(blog=blog))
        likes, dislikes, user_reaction = _count_reactions(reactions, voter_key)

        return Response(
            {
                "likes": likes,
                "dislikes": dislikes,
                "user_reaction": user_reaction,
            }
        )


class CommentReactionToggleView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ReactionThrottle]

    def post(self, request, comment_id: int):
        comment = get_object_or_404(Comment, pk=comment_id)
        serializer = ReactionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        value = serializer.validated_data["value"]

        voter_key = get_voter_key(request)
        existing = CommentReaction.objects.filter(
            comment=comment, voter_key=voter_key
        ).first()

        if existing is None:
            CommentReaction.objects.create(
                comment=comment, voter_key=voter_key, value=value
            )
        elif existing.value == value:
            existing.delete()
        else:
            existing.value = value
            existing.save(update_fields=["value"])

        reactions = list(CommentReaction.objects.filter(comment=comment))
        likes, dislikes, user_reaction = _count_reactions(reactions, voter_key)

        return Response(
            {
                "likes": likes,
                "dislikes": dislikes,
                "user_reaction": user_reaction,
            }
        )


class CommentDeleteView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def delete(self, request, comment_id: int):
        comment = get_object_or_404(Comment, pk=comment_id)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


