from django.db import models
from django.conf import settings

class ThemeSettings(models.Model):
    """Global theme settings for the application"""
    name = models.CharField(max_length=100, default="Default Theme")
    primary_color_start = models.CharField(max_length=7, default="#9966CC")  # Admin purple
    primary_color_end = models.CharField(max_length=7, default="#50C878")   # Staff green
    secondary_color_start = models.CharField(max_length=7, default="#FFA500") # Customer orange
    secondary_color_end = models.CharField(max_length=7, default="#FF69B4")  # Customer pink
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Theme Setting"
        verbose_name_plural = "Theme Settings"
    
    def __str__(self):
        return str(self.name)

class UserRoleTheme(models.Model):
    """Role-specific theme settings"""
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('customer', 'Customer'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, unique=True)
    primary_color_start = models.CharField(max_length=7)
    primary_color_end = models.CharField(max_length=7)
    secondary_color_start = models.CharField(max_length=7)
    secondary_color_end = models.CharField(max_length=7)
    
    # Gradient settings
    gradient_angle = models.IntegerField(default=135)  # degrees
    gradient_type = models.CharField(
        max_length=20, 
        choices=[
            ('linear', 'Linear Gradient'),
            ('radial', 'Radial Gradient'),
        ],
        default='linear'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Role Theme"
        verbose_name_plural = "User Role Themes"
    
    def __str__(self):
        return f"{self.get_role_display()} Theme"

class UserThemePreference(models.Model):
    """Individual user theme preferences (optional override)"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='theme_preference')
    primary_color_start = models.CharField(max_length=7, blank=True, null=True)
    primary_color_end = models.CharField(max_length=7, blank=True, null=True)
    secondary_color_start = models.CharField(max_length=7, blank=True, null=True)
    secondary_color_end = models.CharField(max_length=7, blank=True, null=True)
    
    # Gradient settings
    gradient_angle = models.IntegerField(default=135)  # degrees
    gradient_type = models.CharField(
        max_length=20, 
        choices=[
            ('linear', 'Linear Gradient'),
            ('radial', 'Radial Gradient'),
        ],
        default='linear'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "User Theme Preference"
        verbose_name_plural = "User Theme Preferences"
    
    def __str__(self):
        return f"{self.user.username} Theme Preference"