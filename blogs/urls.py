from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BlogCommentCreateView,
    BlogInteractionsView,
    BlogReactionToggleView,
    BlogViewSet,
    CommentDeleteView,
    CommentReactionToggleView,
    TagViewSet,
)


router = DefaultRouter()

router.register(r'posts', BlogViewSet)
router.register(r'tag', TagViewSet)

urlpatterns = [
    path('posts/<int:blog_id>/interactions/', BlogInteractionsView.as_view(), name='blog-interactions'),
    path('posts/<int:blog_id>/comments/', BlogCommentCreateView.as_view(), name='blog-comment-create'),
    path('posts/<int:blog_id>/react/', BlogReactionToggleView.as_view(), name='blog-react'),
    path('comments/<int:comment_id>/react/', CommentReactionToggleView.as_view(), name='comment-react'),
    path('comments/<int:comment_id>/', CommentDeleteView.as_view(), name='comment-delete'),
    path('', include(router.urls)),
]
