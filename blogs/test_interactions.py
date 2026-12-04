import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient

from blogs.factories import TagFactory, UserFactory
from blogs.models import Blog, Comment


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def blog_post():
    user = UserFactory()
    tag = TagFactory(name="Django")
    blog = Blog.objects.create(
        user=user,
        title="Testowy wpis",
        content="Tresc wpisu do testow komentarzy i reakcji.",
    )
    blog.tags.add(tag)
    return blog


@pytest.mark.django_db
def test_anonymous_comment_and_unlimited_nested_replies(blog_post):
    client = APIClient()

    res1 = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Kasia", "content": "Poziom 1"},
        format="json",
    )
    assert res1.status_code == 201
    c1_id = res1.data["id"]

    res2 = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Tomek", "content": "Poziom 2", "parent": c1_id},
        format="json",
    )
    assert res2.status_code == 201
    c2_id = res2.data["id"]

    res3 = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Ola", "content": "Poziom 3", "parent": c2_id},
        format="json",
    )
    assert res3.status_code == 201
    c3_id = res3.data["id"]

    res4 = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Marek", "content": "Poziom 4", "parent": c3_id},
        format="json",
    )
    assert res4.status_code == 201

    interactions = client.get(f"/api/blogs/posts/{blog_post.id}/interactions/")
    assert interactions.status_code == 200
    assert interactions.data["comments_count"] == 4

    root = interactions.data["comments"][0]
    assert root["author_name"] == "Kasia"
    assert root["replies"][0]["author_name"] == "Tomek"
    assert root["replies"][0]["replies"][0]["author_name"] == "Ola"
    assert root["replies"][0]["replies"][0]["replies"][0]["author_name"] == "Marek"


@pytest.mark.django_db
def test_blog_reaction_toggle_and_switch(blog_post):
    client = APIClient()

    # Like
    res = client.post(
        f"/api/blogs/posts/{blog_post.id}/react/",
        {"value": 1},
        format="json",
    )
    assert res.status_code == 200
    assert res.data == {"likes": 1, "dislikes": 0, "user_reaction": 1}

    # Switch to dislike
    res = client.post(
        f"/api/blogs/posts/{blog_post.id}/react/",
        {"value": -1},
        format="json",
    )
    assert res.status_code == 200
    assert res.data == {"likes": 0, "dislikes": 1, "user_reaction": -1}

    # Toggle off dislike
    res = client.post(
        f"/api/blogs/posts/{blog_post.id}/react/",
        {"value": -1},
        format="json",
    )
    assert res.status_code == 200
    assert res.data == {"likes": 0, "dislikes": 0, "user_reaction": 0}


@pytest.mark.django_db
def test_comment_reaction_and_multiple_voters(blog_post):
    comment = Comment.objects.create(
        blog=blog_post,
        author_name="Jan",
        content="Swietny artykul!",
    )
    client = APIClient()

    res1 = client.post(
        f"/api/blogs/comments/{comment.id}/react/",
        {"value": 1},
        format="json",
        REMOTE_ADDR="10.0.0.1",
    )
    assert res1.status_code == 200
    assert res1.data == {"likes": 1, "dislikes": 0, "user_reaction": 1}

    res2 = client.post(
        f"/api/blogs/comments/{comment.id}/react/",
        {"value": -1},
        format="json",
        REMOTE_ADDR="10.0.0.2",
    )
    assert res2.status_code == 200
    assert res2.data == {"likes": 1, "dislikes": 1, "user_reaction": -1}


@pytest.mark.django_db
def test_antispam_honeypot_links_and_duplicate(blog_post):
    client = APIClient()

    # Honeypot filled -> rejected
    honeypot_res = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {
            "author_name": "Bot",
            "content": "Normal text",
            "website": "https://spam.example.com",
        },
        format="json",
    )
    assert honeypot_res.status_code == 400

    # Too many links -> rejected
    links_res = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {
            "author_name": "Bot",
            "content": "Check https://a.com https://b.com https://c.com",
        },
        format="json",
    )
    assert links_res.status_code == 400

    # Valid comment followed immediately by identical duplicate -> rejected
    ok_res = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Jan", "content": "Fajny post"},
        format="json",
    )
    assert ok_res.status_code == 201

    dup_res = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Jan", "content": "Fajny post"},
        format="json",
    )
    assert dup_res.status_code == 400
    assert Comment.objects.count() == 1


@pytest.mark.django_db
def test_comment_rate_limit(blog_post):
    client = APIClient()

    for i in range(5):
        res = client.post(
            f"/api/blogs/posts/{blog_post.id}/comments/",
            {"author_name": "Jan", "content": f"Komentarz numer {i}"},
            format="json",
            REMOTE_ADDR="10.0.0.99",
        )
        assert res.status_code == 201

    blocked = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Jan", "content": "Szosty komentarz za szybko"},
        format="json",
        REMOTE_ADDR="10.0.0.99",
    )
    assert blocked.status_code == 429


@pytest.mark.django_db
def test_parent_from_another_blog_is_rejected(blog_post):
    other_blog = Blog.objects.create(
        user=blog_post.user,
        title="Inny wpis",
        content="Inna tresc",
    )
    foreign_comment = Comment.objects.create(
        blog=other_blog,
        author_name="Adam",
        content="Komentarz pod innym wpisem",
    )
    client = APIClient()

    res = client.post(
        f"/api/blogs/posts/{blog_post.id}/comments/",
        {"author_name": "Jan", "content": "Proba podpiecia", "parent": foreign_comment.id},
        format="json",
    )
    assert res.status_code == 400


@pytest.mark.django_db
def test_only_admin_can_delete_comment(blog_post):
    comment = Comment.objects.create(
        blog=blog_post,
        author_name="Troll",
        content="Do usuniecia",
    )
    regular_user = UserFactory(is_staff=False, is_superuser=False)
    admin_user = UserFactory(is_staff=True, is_superuser=True)

    # Anonymous cannot delete
    anon_client = APIClient()
    assert anon_client.delete(f"/api/blogs/comments/{comment.id}/").status_code in [401, 403]

    # Regular authenticated user cannot delete
    user_client = APIClient()
    user_client.force_authenticate(user=regular_user)
    assert user_client.delete(f"/api/blogs/comments/{comment.id}/").status_code == 403

    # Admin can delete
    admin_client = APIClient()
    admin_client.force_authenticate(user=admin_user)
    assert admin_client.delete(f"/api/blogs/comments/{comment.id}/").status_code == 204
    assert Comment.objects.count() == 0


@pytest.mark.django_db
def test_https_proxy_header_and_media_serving_with_debug_false(tmp_path):
    user = UserFactory()
    tag = TagFactory(name="Media")
    image_file = SimpleUploadedFile("sample.png", b"png-bytes", content_type="image/png")

    with override_settings(
        MEDIA_ROOT=tmp_path,
        DEBUG=False,
        ALLOWED_HOSTS=["example.com", "testserver"],
    ):
        blog = Blog.objects.create(
            user=user,
            title="Wpis ze zdjeciem",
            content="Tresc wpisu",
            image=image_file,
        )
        blog.tags.add(tag)

        client = APIClient()
        res = client.get(
            "/api/blogs/posts/",
            HTTP_HOST="example.com",
            HTTP_X_FORWARDED_PROTO="https",
        )
        assert res.status_code == 200
        image_url = res.data["results"][0]["image"]
        assert image_url.startswith("https://example.com/media/")

        media_res = client.get(f"/media/{blog.image.name}")
        assert media_res.status_code == 200
        assert b"".join(media_res.streaming_content) == b"png-bytes"
