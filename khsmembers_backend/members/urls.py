# khsmembers_backend/members/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserRegistrationView, UserLoginView, UserLogoutView, UserProfileView,
    MembershipTypeViewSet, MemberProfileViewSet, BulkMemberUploadView,
    BulkMemberUpdateView,
    BulkMemberExportView # <-- New import
)

router = DefaultRouter()
router.register(r'members', MemberProfileViewSet, basename='member-profile')
router.register(r'membership-types', MembershipTypeViewSet)

urlpatterns = [
    path('register/', UserRegistrationView.as_view(), name='register'),
    path('login/', UserLoginView.as_view(), name='login'),
    path('logout/', UserLogoutView.as_view(), name='logout'),
    path('me/', UserProfileView.as_view(), name='user-profile'),
    path('members/upload/', BulkMemberUploadView.as_view(), name='bulk-member-upload'),
    path('members/update/', BulkMemberUpdateView.as_view(), name='bulk-member-update'),
    path('members/export/', BulkMemberExportView.as_view(), name='bulk-member-export'), # <-- New path
    path('', include(router.urls)),
]