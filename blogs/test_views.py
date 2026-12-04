import pytest
from rest_framework.test import APIClient
from users.models import User
from blogs.models import Tag, Blog

@pytest.mark.django_db
def test_anonymous_user_cannot_create_blog():
    client = APIClient()
    
    response = client.post('/api/tags/posts/', {'title': 'Hacked!'})
    
   
    assert response.status_code in [401, 403]
    
    assert Blog.objects.count() == 0

#@pytest.mark.django_db
