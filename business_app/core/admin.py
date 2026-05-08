from django import forms
from django.contrib import admin

from .models import BackupHistory, ThemeSettings, UserRoleTheme, UserThemePreference


@admin.register(BackupHistory)
class BackupHistoryAdmin(admin.ModelAdmin):
    """Read-only audit log for backups. Don't allow add/edit from the admin —
    the entries are written by code paths that need to record sha256, file
    size, and trigger atomically alongside the dump."""

    list_display = ("filename", "status", "trigger", "size_display",
                    "email_sent", "created_at", "created_by")
    list_filter = ("status", "trigger", "email_sent", "created_at")
    search_fields = ("filename", "sha256", "error", "created_by__username")
    readonly_fields = [f.name for f in BackupHistory._meta.fields]
    ordering = ("-created_at",)

    @admin.display(description="Size", ordering="size_bytes")
    def size_display(self, obj):
        # filesizeformat-equivalent for the changelist column
        n = obj.size_bytes
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if n < 1024:
                return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
            n /= 1024
        return f"{n:.1f} PB"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class ThemeSettingsForm(forms.ModelForm):
    class Meta:
        model = ThemeSettings
        fields = '__all__'
        widgets = {
            'primary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'primary_color_end': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_end': forms.TextInput(attrs={'type': 'color'}),
        }

class ThemeSettingsAdmin(admin.ModelAdmin):
    form = ThemeSettingsForm
    list_display = ('name', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name',)
    ordering = ('-is_active', '-updated_at')

class UserRoleThemeForm(forms.ModelForm):
    class Meta:
        model = UserRoleTheme
        fields = '__all__'
        widgets = {
            'primary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'primary_color_end': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_end': forms.TextInput(attrs={'type': 'color'}),
        }

class UserRoleThemeAdmin(admin.ModelAdmin):
    form = UserRoleThemeForm
    list_display = ('role', 'primary_color_start', 'primary_color_end', 'gradient_type')
    list_filter = ('role', 'gradient_type')
    ordering = ('role',)

class UserThemePreferenceForm(forms.ModelForm):
    class Meta:
        model = UserThemePreference
        fields = '__all__'
        widgets = {
            'primary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'primary_color_end': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_start': forms.TextInput(attrs={'type': 'color'}),
            'secondary_color_end': forms.TextInput(attrs={'type': 'color'}),
        }

class UserThemePreferenceAdmin(admin.ModelAdmin):
    form = UserThemePreferenceForm
    list_display = ('user', 'primary_color_start', 'primary_color_end')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    ordering = ('user__username',)

# Register your models here.
admin.site.register(ThemeSettings, ThemeSettingsAdmin)
admin.site.register(UserRoleTheme, UserRoleThemeAdmin)
admin.site.register(UserThemePreference, UserThemePreferenceAdmin)