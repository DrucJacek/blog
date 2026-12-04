from django.db import models
from users.models import User

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    
    def __str__(self) -> str: 
        return self.name

class Blog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blogs")
    title = models.CharField(max_length=50)
    date = models.DateField(auto_now_add=True)
    content = models.TextField(max_length=10000)
    tags = models.ManyToManyField(Tag, related_name="blogs")
    image = models.ImageField(upload_to="blogs/", blank=True, null=True)

    def __str__(self):
        return f"'{self.title}' | {self.date}"


class Comment(models.Model):
    blog = models.ForeignKey(Blog, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
    )
    author_name = models.CharField(max_length=50)
    content = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.author_name}: {self.content[:40]}"


class BlogReaction(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [
        (LIKE, "Like"),
        (DISLIKE, "Dislike"),
    ]

    blog = models.ForeignKey(Blog, on_delete=models.CASCADE, related_name="reactions")
    voter_key = models.CharField(max_length=64)
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["blog", "voter_key"],
                name="unique_blog_reaction_per_voter",
            )
        ]

    def __str__(self):
        return f"Blog {self.blog_id} | {self.get_value_display()}"


class CommentReaction(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [
        (LIKE, "Like"),
        (DISLIKE, "Dislike"),
    ]

    comment = models.ForeignKey(
        Comment, on_delete=models.CASCADE, related_name="reactions"
    )
    voter_key = models.CharField(max_length=64)
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["comment", "voter_key"],
                name="unique_comment_reaction_per_voter",
            )
        ]

    def __str__(self):
        return f"Comment {self.comment_id} | {self.get_value_display()}"
