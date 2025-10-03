from django.apps import apps

def theme_processor(request):
    """
    Context processor to add theme variables to all templates
    """
    # Default theme values
    theme_data = {
        'primary_color_start': '#9966CC',  # Default admin purple
        'primary_color_end': '#50C878',    # Default staff green
        'secondary_color_start': '#FFA500', # Default customer orange
        'secondary_color_end': '#FF69B4',   # Default customer pink
        'gradient_angle': 135,
        'gradient_type': 'linear',
    }
    
    # Get models dynamically to avoid import issues
    ThemeSettings = apps.get_model('core', 'ThemeSettings')
    UserRoleTheme = apps.get_model('core', 'UserRoleTheme')
    UserThemePreference = apps.get_model('core', 'UserThemePreference')
    
    # Check for global theme settings
    try:
        global_theme = ThemeSettings.objects.filter(is_active=True).first()
        if global_theme:
            theme_data.update({
                'primary_color_start': global_theme.primary_color_start,
                'primary_color_end': global_theme.primary_color_end,
                'secondary_color_start': global_theme.secondary_color_start,
                'secondary_color_end': global_theme.secondary_color_end,
            })
    except Exception:
        pass
    
    if request.user.is_authenticated:
        # Check if user has custom theme preference
        try:
            user_theme = request.user.theme_preference
            if user_theme.primary_color_start:
                theme_data.update({
                    'primary_color_start': user_theme.primary_color_start or theme_data['primary_color_start'],
                    'primary_color_end': user_theme.primary_color_end or theme_data['primary_color_end'],
                    'secondary_color_start': user_theme.secondary_color_start or theme_data['secondary_color_start'],
                    'secondary_color_end': user_theme.secondary_color_end or theme_data['secondary_color_end'],
                    'gradient_angle': user_theme.gradient_angle,
                    'gradient_type': user_theme.gradient_type,
                })
        except Exception:
            # No custom user theme, check role-based theme
            role = 'customer'  # Default role
            if request.user.is_superuser or (hasattr(request.user, 'groups') and request.user.groups.filter(name='Admin').exists()):
                role = 'admin'
            elif hasattr(request.user, 'groups') and request.user.groups.filter(name='Staff').exists():
                role = 'staff'
            
            try:
                role_theme = UserRoleTheme.objects.get(role=role)
                theme_data.update({
                    'primary_color_start': role_theme.primary_color_start,
                    'primary_color_end': role_theme.primary_color_end,
                    'secondary_color_start': role_theme.secondary_color_start,
                    'secondary_color_end': role_theme.secondary_color_end,
                    'gradient_angle': role_theme.gradient_angle,
                    'gradient_type': role_theme.gradient_type,
                })
            except Exception:
                # Use default theme values or global theme
                pass
    
    # Add gradient CSS functions for easy use in templates
    if theme_data['gradient_type'] == 'linear':
        theme_data['primary_gradient'] = f"linear-gradient({theme_data['gradient_angle']}deg, {theme_data['primary_color_start']}, {theme_data['primary_color_end']})"
        theme_data['secondary_gradient'] = f"linear-gradient({theme_data['gradient_angle']}deg, {theme_data['secondary_color_start']}, {theme_data['secondary_color_end']})"
    else:
        theme_data['primary_gradient'] = f"radial-gradient({theme_data['primary_color_start']}, {theme_data['primary_color_end']})"
        theme_data['secondary_gradient'] = f"radial-gradient({theme_data['secondary_color_start']}, {theme_data['secondary_color_end']})"
    
    return {'theme': theme_data}