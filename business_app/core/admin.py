from django.contrib import admin
from django import forms
from .models import ThemeSettings, UserRoleTheme, UserThemePreference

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