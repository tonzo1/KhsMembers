# khsmembers_backend/members/admin.py

from django.contrib import admin
from .models import User, MembershipType, MemberProfile

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_superuser')

@admin.register(MembershipType)
class MembershipTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'duration', 'is_active')
    list_filter = ('is_active',)

@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'membership_type', 'membership_start_date', 'membership_end_date', 'status', 'is_active', 'is_subscribed')
    list_filter = ('membership_type', 'status', 'is_active', 'is_subscribed')
    search_fields = ('user__username', 'user__email', 'address', 'city')
    
    # Optional: adds a date hierarchy for easier navigation
    date_hierarchy = 'membership_start_date'