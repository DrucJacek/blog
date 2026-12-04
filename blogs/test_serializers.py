import pytest
from users.models import User
from blogs.models import Blog, Tag
from blogs.serializers import BlogSerializer
@pytest.mark.django_db
def test_my_user():
    User.objects.create(username='me', password='me1234')
    me = User.objects.get(username='me')
    assert me.username == 'me'

@pytest.mark.django_db
def test_validate_tags_empty():
    invalid_data = {
        'title': 'test post',
        'content': 'tests',
        'date': '2026-11-16',
        'tags': []
    }
    serializer = BlogSerializer(data=invalid_data)

    assert serializer.is_valid() == False
    assert "You must choose at least one tag" in str(serializer.errors['tags'])

@pytest.mark.django_db
def test_validate_tags_full():
    tag = Tag.objects.create(name="DJANGO")
    valid_data = {
        'title': 'test post',
        'content': 'tests',
        'date': '2026-11-16',
        'tags': [tag.id]
    }
    serializer = BlogSerializer(data=valid_data)

    assert serializer.is_valid() == True