import os
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify

# ─────────────────────────────────────────────────────────────────────────────
# CORE CONTENT MODELS
# ─────────────────────────────────────────────────────────────────────────────

class Genre(models.Model):
    label = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    description = models.TextField(blank=True, default='')
    icon = models.CharField(max_length=50, blank=True, default='🎬')

    class Meta:
        ordering = ['label']
        verbose_name_plural = 'Genres'

    def __str__(self):
        return self.label

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.label)
        super().save(*args, **kwargs)


class Department(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Departments'

    def __str__(self):
        return self.name


class Person(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'People'

    def __str__(self):
        return self.name


# ─────────────────────────────────────────────────────────────────────────────
# MOOD CHOICES — For mood-based filtering
# ─────────────────────────────────────────────────────────────────────────────

MOOD_CHOICES = [
    ('action', 'Action'),
    ('chill', 'Chill'),
    ('romantic', 'Romantic'),
    ('thrilling', 'Thrilling'),
    ('funny', 'Funny'),
    ('emotional', 'Emotional'),
    ('inspiring', 'Inspiring'),
]

LANGUAGE_CHOICES = [
    ('en', 'English'),
    ('hi', 'Hindi'),
    ('ta', 'Tamil'),
    ('te', 'Telugu'),
    ('ml', 'Malayalam'),
    ('kn', 'Kannada'),
    ('fr', 'French'),
    ('es', 'Spanish'),
    ('ja', 'Japanese'),
    ('ko', 'Korean'),
    ('other', 'Other'),
]


class Movie(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    tagline = models.CharField(max_length=510, blank=True, null=True)
    storyline = models.TextField()
    runtime = models.PositiveIntegerField(help_text='Runtime in minutes')
    rating = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(10.0)])
    release_date = models.DateField()

    # FreeLoot new fields
    is_premium = models.BooleanField(default=False, help_text='Premium content (requires subscription)')
    is_featured = models.BooleanField(default=False, help_text='Feature on homepage hero')
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='en')
    director = models.CharField(max_length=255, blank=True, default='')
    cast = models.TextField(blank=True, default='', help_text='Comma-separated cast members')
    watch_count = models.PositiveIntegerField(default=0)
    mood_tags = models.CharField(max_length=255, blank=True, default='', help_text='Comma-separated mood tags')

    # Video files
    video_url = models.URLField(max_length=1000, blank=True, null=True, help_text='HLS .m3u8 or MP4 URL')
    video_file = models.FileField(upload_to='movies/videos/', blank=True, null=True)
    trailer_url = models.URLField(max_length=1000, blank=True, null=True)

    class Meta:
        ordering = ['title']
        verbose_name_plural = 'Movies'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        value = "%s-%s" % (self.title, self.release_date.strftime('%Y'))
        self.slug = slugify(value, allow_unicode=True)
        super().save(*args, **kwargs)

    def year(self):
        return self.release_date.strftime('%Y')

    def runtime_display(self):
        """Return runtime as Xh Ym string."""
        hours = self.runtime // 60
        mins = self.runtime % 60
        if hours > 0:
            return f'{hours}h {mins}m'
        return f'{mins}m'

    def get_mood_list(self):
        """Return mood tags as a list."""
        if self.mood_tags:
            return [m.strip() for m in self.mood_tags.split(',') if m.strip()]
        return []

    def get_cast_list(self):
        """Return cast as a list."""
        if self.cast:
            return [c.strip() for c in self.cast.split(',') if c.strip()]
        return []

    def average_rating(self):
        """Return average review rating (1-5 scale)."""
        from django.db.models import Avg
        try:
            result = self.reviews.aggregate(avg=Avg('rating'))
            return round(result['avg'] or 0, 1)
        except Exception:
            return 0

    def review_count(self):
        try:
            return self.reviews.count()
        except Exception:
            return 0


class MovieGenre(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='movie_genres')
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT)

    class Meta:
        verbose_name_plural = 'Movie Genres'

    def __str__(self):
        return '{} - {}'.format(self.genre.label, self.movie.title)


class MovieCredit(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    person = models.ForeignKey(Person, on_delete=models.PROTECT)

    class Meta:
        verbose_name_plural = 'Movie Credits'

    def __str__(self):
        return f'{self.person.name} — {self.movie.title}'


# ─────────────────────────────────────────────────────────────────────────────
# TV SHOW MODELS
# ─────────────────────────────────────────────────────────────────────────────

class TVShow(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    storyline = models.TextField()
    runtime = models.PositiveIntegerField(help_text='Avg episode runtime in minutes')
    rating = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(10.0)])
    release_date = models.DateField()
    is_premium = models.BooleanField(default=False)
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='en')
    watch_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['title']
        verbose_name_plural = 'TV Shows'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        value = "%s-%s" % (self.title, self.release_date.strftime('%Y'))
        self.slug = slugify(value, allow_unicode=True)
        super().save(*args, **kwargs)

    def year(self):
        return self.release_date.strftime('%Y')


class TVShowGenre(models.Model):
    tvshow = models.ForeignKey(TVShow, on_delete=models.PROTECT)
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT)

    class Meta:
        verbose_name_plural = 'TV Show Genres'

    def __str__(self):
        return f'{self.genre.label} — {self.tvshow.title}'


class TVShowCredit(models.Model):
    tvshow = models.ForeignKey(TVShow, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    person = models.ForeignKey(Person, on_delete=models.PROTECT)

    class Meta:
        verbose_name_plural = 'TV Show Credits'


class Episode(models.Model):
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    storyline = models.TextField()
    rating = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(10.0)])
    runtime = models.PositiveIntegerField(default=0, help_text='Runtime in minutes')
    video_url = models.URLField(max_length=1000, blank=True, null=True)
    video_file = models.FileField(upload_to='episodes/videos/', blank=True, null=True)

    class Meta:
        verbose_name_plural = 'Episodes'

    def __str__(self):
        return f'Ep {self.number}: {self.title}'


class SeasonAndEpisode(models.Model):
    tvshow = models.ForeignKey(TVShow, on_delete=models.CASCADE, related_name='tvshow')
    season = models.PositiveIntegerField()
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE, related_name='episode')

    class Meta:
        verbose_name_plural = 'Season and Episode'
        ordering = ['season', 'episode__number']

    def __str__(self):
        return f'{self.tvshow.title} S{self.season}E{self.episode.number}'


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE / MEDIA UPLOAD FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def movie_poster_rename(instance, filename):
    ext = filename.split('.')[-1]
    filename = '{}.{}'.format(instance.movie.slug, ext)
    return os.path.join('movie/posters', filename)


def movie_banner_rename(instance, filename):
    ext = filename.split('.')[-1]
    filename = '{}.{}'.format(instance.movie.slug, ext)
    return os.path.join('movie/banners', filename)


def tvshow_poster_rename(instance, filename):
    ext = filename.split('.')[-1]
    filename = '{}.{}'.format(instance.tvshow.slug, ext)
    return os.path.join('tvshow/posters', filename)


def tvshow_banner_rename(instance, filename):
    ext = filename.split('.')[-1]
    filename = '{}.{}'.format(instance.tvshow.slug, ext)
    return os.path.join('tvshow/banners', filename)


class MoviePoster(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='movie_poster')
    poster = models.ImageField(upload_to=movie_poster_rename)

    def __str__(self):
        return self.movie.title


class TVShowPoster(models.Model):
    tvshow = models.ForeignKey(TVShow, on_delete=models.CASCADE, related_name='tvshow_poster')
    poster = models.ImageField(upload_to=tvshow_poster_rename)

    def __str__(self):
        return self.tvshow.title


class MovieBanner(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='movie_banner')
    banner = models.ImageField(upload_to=movie_banner_rename)

    def __str__(self):
        return self.movie.title


class TVShowBanner(models.Model):
    tvshow = models.ForeignKey(TVShow, on_delete=models.CASCADE, related_name='tvshow_banner')
    banner = models.ImageField(upload_to=tvshow_banner_rename)

    def __str__(self):
        return self.tvshow.title
