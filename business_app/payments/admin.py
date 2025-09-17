from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import Payment

User = get_user_model()


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user_id', 'amount', 'status', 
        'recorded_by', 'approved_by', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'recorded_by', 'approved_by']
    search_fields = ['user_id', 'recorded_by__username', 'approved_by__username']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 25
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('user_id', 'amount', 'status')
        }),
        ('User Information', {
            'fields': ('recorded_by', 'approved_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('recorded_by', 'approved_by')
    
    def has_add_permission(self, request):
        # Only allow admins to add payments through admin interface
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        # Only allow admins to change payments
        return request.user.is_superuser
    
    def has_delete_permission(self, request, obj=None):
        # Only allow superusers to delete payments
        return request.user.is_superuser
