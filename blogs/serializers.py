import re
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Blog, Comment, Tag

URL_PATTERN = re.compile(r"(https?://|www\.)", re.IGNORECASE)


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name']


class BlogSerializer(serializers.ModelSerializer):
    queryset = Tag.objects.all()
    tags = serializers.PrimaryKeyRelatedField(many=True, queryset=queryset)

    class Meta:
        model = Blog
        fields = ['id', 'title', 'date', 'content', 'tags', 'image']

    def validate_tags(self, data):
        if len(data) == 0:
            raise serializers.ValidationError("You must choose at least one tag")

        return data


class CommentCreateSerializer(serializers.ModelSerializer):
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Comment.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Comment
        fields = ['author_name', 'content', 'parent', 'website']

    def validate_website(self, value):
        if value.strip():
            raise serializers.ValidationError("Spam detected.")
        return value

    def validate_author_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Nick musi miec co najmniej 2 znaki.")
        return cleaned

    def validate_content(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Komentarz musi miec co najmniej 2 znaki.")
        if len(URL_PATTERN.findall(cleaned)) > 2:
            raise serializers.ValidationError("Komentarz zawiera zbyt wiele linkow.")
        return cleaned

    def validate(self, attrs):
        blog = self.context["blog"]
        parent = attrs.get("parent")
        if parent is not None and parent.blog_id != blog.id:
            raise serializers.ValidationError(
                {"parent": "Komentarz nadrzedny nie nalezy do tego wpisu."}
            )

        cutoff = timezone.now() - timedelta(seconds=60)
        duplicate_exists = Comment.objects.filter(
            blog=blog,
            author_name=attrs["author_name"],
            content=attrs["content"],
            created_at__gte=cutoff,
        ).exists()
        if duplicate_exists:
            raise serializers.ValidationError(
                "Taki sam komentarz zostal juz przed chwila dodany."
            )

        attrs.pop("website", None)
        return attrs


class ReactionInputSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=[1, -1])
