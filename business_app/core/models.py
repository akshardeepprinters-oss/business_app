from django.conf import settings
from django.db import models



class BackupHistory(models.Model):
    """Audit row for every backup attempt (manual, scheduled, or pre-restore).

    A row is written even when the dump fails so the admin UI can show that
    backups are broken. The actual file lives at ``settings.BACKUP_DIR /
    filename`` while the file exists; ``size_bytes`` and ``sha256`` are
    captured at creation so we can detect tampering or corruption later even
    after the file is rotated out.
    """

    TRIGGER_MANUAL = "manual"
    TRIGGER_SCHEDULED = "scheduled"
    TRIGGER_PRE_RESTORE = "pre_restore"
    TRIGGER_COMMAND = "command"
    TRIGGER_CHOICES = [
        (TRIGGER_MANUAL, "Manual (admin UI)"),
        (TRIGGER_SCHEDULED, "Scheduled (Celery beat)"),
        (TRIGGER_PRE_RESTORE, "Pre-restore snapshot"),
        (TRIGGER_COMMAND, "manage.py backup"),
    ]

    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_RESTORED = "restored"  # Used by the restore flow
    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
        (STATUS_RESTORED, "Restored from"),
    ]

    filename = models.CharField(max_length=255, unique=True)
    path = models.CharField(max_length=1024, blank=True)
    size_bytes = models.BigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True)
    trigger = models.CharField(
        max_length=20,
        choices=TRIGGER_CHOICES,
        default=TRIGGER_MANUAL,
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_SUCCESS,
    )
    email_sent = models.BooleanField(default=False)
    email_recipients = models.CharField(max_length=512, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="backup_records",
        help_text="Admin who triggered this backup, if any.",
    )
    # When this row represents a pre-restore snapshot, which restore did it
    # belong to?
    restore_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pre_restore_snapshots",
        help_text="If status='restored', the BackupHistory row we restored FROM.",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Backup History"
        verbose_name_plural = "Backup History"

    def __str__(self):
        return f"{self.filename} [{self.status}] {self.created_at:%Y-%m-%d %H:%M}"

    @property
    def file_exists(self):
        import os
        return bool(self.path) and os.path.exists(self.path)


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


class UpdateMessage(models.Model):
    """Messages for the dashboard update box (WhatsApp-like group chat).
    
    Only admin and staff users can post messages. All admin/staff users
    can see the full message history in a chat-style widget on the dashboard.
    """
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='update_messages',
    )
    message = models.TextField()
    image = models.ImageField(upload_to='chat_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Update Message'
        verbose_name_plural = 'Update Messages'
    
    def __str__(self):
        return f"{self.sender.username}: {self.message[:50]}"