from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models.signals import post_save, post_delete
from django.utils import timezone

from base.models import Movie

# ─────────────────────────────────────────────────────────────────────────────
# PROFILE
# ─────────────────────────────────────────────────────────────────────────────

def profile_pic_rename(instance, filename):
    import os
    ext = filename.split('.')[-1]
    filename = f'profile_{instance.user.id}.{ext}'
    return os.path.join('profiles', filename)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, blank=True, null=True)
    name = models.CharField(max_length=255, blank=True, default='')
    username = models.CharField(max_length=25, blank=True, null=True)
    email = models.EmailField(max_length=555, blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True, default='')
    profile_pic = models.ImageField(upload_to=profile_pic_rename, blank=True, null=True)
    favorite_genre = models.CharField(max_length=100, blank=True, default='')
    is_public_watchlist = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    def __str__(self):
        return str(self.user.username)

    def get_avatar_color(self):
        """Generate a consistent avatar background color from username."""
        colors = ['#e50914', '#e8b430', '#2ecc71', '#3498db', '#9b59b6', '#e67e22']
        idx = sum(ord(c) for c in (self.username or 'U')) % len(colors)
        return colors[idx]

    def get_initials(self):
        """Get initials for avatar display."""
        name = self.name or self.username or 'U'
        parts = name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return name[0].upper() if name else 'U'


# ─────────────────────────────────────────────────────────────────────────────
# CONTENT TYPE CHOICES
# ─────────────────────────────────────────────────────────────────────────────

TYPE = [
    ('Null', 'N'),
    ('Movies', 'M'),
    ('TVShows', 'T'),
]


# ─────────────────────────────────────────────────────────────────────────────
# WATCHLIST & HISTORY
# ─────────────────────────────────────────────────────────────────────────────

class Watchlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    type = models.CharField(max_length=15, choices=TYPE, default='N')
    slug = models.CharField(max_length=255, null=True, blank=True)
    added_at = models.DateTimeField(auto_now_add=True, null=True)

    def __str__(self):
        return '{} - {}'.format(str(self.user.username), str(self.slug))


class History(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    date = models.DateField()
    type = models.CharField(max_length=15, choices=TYPE, default='N')
    slug = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return '{} - {} - {}'.format(str(self.user.username), str(self.date), str(self.slug))


# ─────────────────────────────────────────────────────────────────────────────
# WATCH PROGRESS — tracks how far a user has watched a movie
# ─────────────────────────────────────────────────────────────────────────────

class WatchProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    progress_seconds = models.PositiveIntegerField(default=0)  # Current position in seconds
    total_seconds = models.PositiveIntegerField(default=0)     # Total duration in seconds
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'movie')
        verbose_name_plural = 'Watch Progress'

    def __str__(self):
        return f'{self.user.username} — {self.movie.title} ({self.progress_percentage()}%)'

    def progress_percentage(self):
        """Return watch percentage (0–100)."""
        if self.total_seconds > 0:
            return round((self.progress_seconds / self.total_seconds) * 100, 1)
        return 0

    def is_verified_watch(self):
        """User has watched more than 20% of the movie."""
        return self.progress_percentage() > 20


# ─────────────────────────────────────────────────────────────────────────────
# USER RATING (existing — kept for backwards compatibility)
# ─────────────────────────────────────────────────────────────────────────────

class UserRating(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    type = models.CharField(max_length=15, choices=TYPE, default='N')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, blank=True, null=True)
    rating = models.IntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(8)])

    def __str__(self):
        return '{} - {} - {}'.format(str(self.user.username), str(self.movie.slug), str(self.rating))


# ─────────────────────────────────────────────────────────────────────────────
# REVIEWS — Structured star-rating reviews (1–5 stars)
# ─────────────────────────────────────────────────────────────────────────────

STAR_CHOICES = [(i, str(i)) for i in range(1, 6)]

SORT_CHOICES = [
    ('recent', 'Most Recent'),
    ('helpful', 'Most Helpful'),
    ('highest', 'Highest Rated'),
    ('lowest', 'Lowest Rated'),
]


class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=STAR_CHOICES, validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=255, blank=True, default='')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    helpful_count = models.PositiveIntegerField(default=0)
    is_verified_watch = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False, help_text='Admin can pin to top')

    class Meta:
        unique_together = ('user', 'movie')
        ordering = ['-created_at']
        verbose_name_plural = 'Reviews'

    def __str__(self):
        return f'{self.user.username} → {self.movie.title} ({self.rating}★)'

    def save(self, *args, **kwargs):
        # Auto-set verified watch status
        try:
            progress = WatchProgress.objects.get(user=self.user, movie=self.movie)
            self.is_verified_watch = progress.is_verified_watch()
        except WatchProgress.DoesNotExist:
            self.is_verified_watch = False
        super().save(*args, **kwargs)


class ReviewHelpful(models.Model):
    """Tracks who found which review helpful (one per user per review)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='helpful_votes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'review')
        verbose_name_plural = 'Review Helpful Votes'

    def __str__(self):
        return f'{self.user.username} found review #{self.review.id} helpful'


# ─────────────────────────────────────────────────────────────────────────────
# COMMENTS — Threaded comments with reactions
# ─────────────────────────────────────────────────────────────────────────────

REACTION_CHOICES = [
    ('👍', 'Thumbs Up'),
    ('❤️', 'Heart'),
    ('😂', 'Laugh'),
    ('😮', 'Wow'),
]


class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='comments')
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)
    is_hidden = models.BooleanField(default=False)  # Soft delete / moderation
    is_deleted = models.BooleanField(default=False)  # User deleted
    report_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Comments'

    def __str__(self):
        return f'{self.user.username} on {self.movie.title}: {self.body[:50]}'

    @property
    def is_reply(self):
        return self.parent is not None

    def time_ago(self):
        """Return human-readable relative time."""
        from django.utils.timesince import timesince
        return timesince(self.created_at)

    def get_reaction_counts(self):
        """Return dict of reaction emoji → count."""
        counts = {}
        for reaction_type, _ in REACTION_CHOICES:
            counts[reaction_type] = self.reactions.filter(reaction_type=reaction_type).count()
        return counts

    def contains_spoiler(self):
        """Check if comment body contains spoiler tags."""
        return '[spoiler]' in self.body.lower()


class CommentReaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='reactions')
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'comment', 'reaction_type')
        verbose_name_plural = 'Comment Reactions'

    def __str__(self):
        return f'{self.user.username} reacted {self.reaction_type} to comment #{self.comment.id}'


# ─────────────────────────────────────────────────────────────────────────────
# COMMENT REPORTS — User-reported problematic comments
# ─────────────────────────────────────────────────────────────────────────────

REPORT_REASON_CHOICES = [
    ('spam', 'Spam'),
    ('hate_speech', 'Hate Speech'),
    ('spoiler', 'Unmarked Spoiler'),
    ('harassment', 'Harassment'),
    ('misinformation', 'Misinformation'),
    ('other', 'Other'),
]

REPORT_STATUS_CHOICES = [
    ('pending', 'Pending Review'),
    ('reviewed', 'Reviewed — Action Taken'),
    ('dismissed', 'Dismissed'),
]


class CommentReport(models.Model):
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='reports')
    reason = models.CharField(max_length=50, choices=REPORT_REASON_CHOICES)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=REPORT_STATUS_CHOICES, default='pending')

    class Meta:
        unique_together = ('reporter', 'comment')
        ordering = ['-created_at']
        verbose_name_plural = 'Comment Reports'

    def __str__(self):
        return f'{self.reporter.username} reported comment #{self.comment.id} ({self.reason})'


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────

NOTIFICATION_TYPES = [
    ('reply', 'Someone replied to your comment'),
    ('new_movie', 'New movie in your favorite genre'),
    ('watchlist_available', 'Your watchlist movie is available'),
    ('subscription_expiry', 'Subscription expiring soon'),
    ('review_helpful', 'Someone found your review helpful'),
    ('general', 'General notification'),
]


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES, default='general')
    title = models.CharField(max_length=255)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True, default='')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Notifications'

    def __str__(self):
        return f'[{self.notification_type}] {self.user.username}: {self.title}'