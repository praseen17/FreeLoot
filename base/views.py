"""
FreeLoot Base Views
Handles: home, movies, tv-shows, search, player
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.http import JsonResponse
from django.views.decorators.cache import cache_page

from plan.models import Subscription
from user.models import Watchlist, UserRating, WatchProgress, Review, Notification
from .models import (
    Movie, MoviePoster, MovieBanner, MovieGenre, TVShow, TVShowPoster,
    Genre, MOOD_CHOICES
)
from .utils import recommend


# ─────────────────────────────────────────────────────────────────────────────
# HOME PAGE
# ─────────────────────────────────────────────────────────────────────────────

def home(request):
    # ── Hero Banner (featured movies)
    banners = MovieBanner.objects.select_related('movie').all()

    # ── Recommendations
    try:
        recommended_for_you = recommend(request)
    except Exception:
        recommended_for_you = list(MoviePoster.objects.select_related('movie').order_by('-movie__rating')[:48])

    # ── Trending (most recently added)
    trending = MoviePoster.objects.select_related('movie').order_by('-movie__release_date')[:48]

    # ── Genre rows
    def get_genre_posters(genre_labels, limit=48):
        q = Q()
        for label in genre_labels:
            q |= Q(genre__label=label)
        genre_movies = MovieGenre.objects.filter(q).values_list('movie__slug', flat=True)[:limit]
        result = []
        for slug in genre_movies:
            try:
                result.append(MoviePoster.objects.get(movie__slug=slug))
            except MoviePoster.DoesNotExist:
                pass
        return result

    action_and_adventure = get_genre_posters(['Action', 'Adventure'])
    science_fiction = get_genre_posters(['Sci-Fi', 'Science Fiction'])
    animation = get_genre_posters(['Animation'], limit=24)
    horror_and_thriller = get_genre_posters(['Horror', 'Thriller'])
    comedy = get_genre_posters(['Comedy'])
    drama = get_genre_posters(['Drama'])

    # ── Subscription plan
    plan = 'Null'
    if request.user.is_authenticated:
        try:
            sub = Subscription.objects.get(user=request.user)
            plan = sub.plan_label()
        except Subscription.DoesNotExist:
            plan = 'Null'

    # ── Continue Watching (for logged-in users)
    continue_watching = []
    if request.user.is_authenticated:
        progress_qs = WatchProgress.objects.filter(
            user=request.user,
            completed=False,
            progress_seconds__gt=30,
        ).select_related('movie').order_by('-updated_at')[:10]
        for prog in progress_qs:
            try:
                poster = MoviePoster.objects.get(movie=prog.movie)
                continue_watching.append({
                    'poster': poster,
                    'progress': prog.progress_percentage(),
                    'seconds': prog.progress_seconds,
                })
            except MoviePoster.DoesNotExist:
                pass

    # ── New Releases (last 90 days)
    from datetime import date, timedelta
    ninety_ago = date.today() - timedelta(days=90)
    new_releases = MoviePoster.objects.filter(
        movie__release_date__gte=ninety_ago
    ).order_by('-movie__release_date')[:24]

    # ── Unread notifications count
    unread_notifications = 0
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(user=request.user, is_read=False).count()

    # ── Mood choices for filter
    mood_choices = MOOD_CHOICES

    context = {
        'banners': banners,
        'recommendedForYou': recommended_for_you,
        'trending': trending,
        'actionandAdventure': action_and_adventure,
        'scienceFiction': science_fiction,
        'animation': animation,
        'horrorandthriller': horror_and_thriller,
        'comedy': comedy,
        'drama': drama,
        'plan': str(plan),
        'continue_watching': continue_watching,
        'new_releases': new_releases,
        'unread_notifications': unread_notifications,
        'mood_choices': mood_choices,
    }

    return render(request, 'home.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# MOVIES LIST PAGE
# ─────────────────────────────────────────────────────────────────────────────

def movies(request):
    posters = MoviePoster.objects.select_related('movie').all()
    genres_list = Genre.objects.all().order_by('label')

    # ── Filters
    selected_genres = request.GET.getlist('genres')
    sort1 = request.GET.get('sort1', '')
    sort2 = request.GET.get('sort2', '')
    min_rating = request.GET.get('min_rating', '')
    language = request.GET.get('language', '')
    mood = request.GET.get('mood', '')

    if selected_genres:
        genre_slugs = list(MovieGenre.objects.filter(
            genre__label__in=selected_genres
        ).values_list('movie__slug', flat=True))
        posters = posters.filter(movie__slug__in=genre_slugs)

    if min_rating:
        try:
            posters = posters.filter(movie__rating__gte=float(min_rating))
        except ValueError:
            pass

    if language:
        posters = posters.filter(movie__language=language)

    if mood:
        posters = posters.filter(movie__mood_tags__icontains=mood)

    # ── Sorting
    sort_map = {
        ('ascending', 'title'): 'movie__title',
        ('ascending', 'release-date'): 'movie__release_date',
        ('ascending', 'rating'): 'movie__rating',
        ('descending', 'title'): '-movie__title',
        ('descending', 'release-date'): '-movie__release_date',
        ('descending', 'rating'): '-movie__rating',
    }
    sort_key = sort_map.get((sort1, sort2), 'movie__title')
    posters = posters.order_by(sort_key)

    # ── Pagination
    page = request.GET.get('page', 1)
    paginator = Paginator(posters, 36)

    try:
        posters = paginator.page(page)
    except PageNotAnInteger:
        posters = paginator.page(1)
        page = 1
    except EmptyPage:
        posters = paginator.page(paginator.num_pages)
        page = paginator.num_pages

    left_idx = max(1, int(page) - 3)
    right_idx = min(paginator.num_pages + 1, int(page) + 4)
    custom_range = range(left_idx, right_idx)

    context = {
        'movies': posters,
        'paginator': paginator,
        'custom_range': custom_range,
        'genres': selected_genres,
        'genres_list': genres_list,
        'sort1': sort1,
        'sort2': sort2,
        'min_rating': min_rating,
        'language': language,
        'mood': mood,
        'mood_choices': MOOD_CHOICES,
    }

    return render(request, 'movies.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# TV SHOWS PAGE
# ─────────────────────────────────────────────────────────────────────────────

def tvShows(request):
    tv_posters = TVShowPoster.objects.select_related('tvshow').all()
    return render(request, 'tv-shows.html', {'tv_shows': tv_posters})


# ─────────────────────────────────────────────────────────────────────────────
# SEARCH PAGE
# ─────────────────────────────────────────────────────────────────────────────

def search(request):
    query = request.GET.get('query', '').strip()
    posters = MoviePoster.objects.none()

    if query:
        # Search by title, genre, director, cast
        posters = MoviePoster.objects.filter(
            Q(movie__title__icontains=query) |
            Q(movie__director__icontains=query) |
            Q(movie__cast__icontains=query) |
            Q(movie__movie_genres__genre__label__icontains=query)
        ).distinct()

    # ── Pagination
    page = request.GET.get('page', 1)
    paginator = Paginator(posters, 36)

    try:
        posters = paginator.page(page)
    except PageNotAnInteger:
        posters = paginator.page(1)
        page = 1
    except EmptyPage:
        posters = paginator.page(paginator.num_pages)
        page = paginator.num_pages

    left_idx = max(1, int(page) - 3)
    right_idx = min(paginator.num_pages + 1, int(page) + 4)
    custom_range = range(left_idx, right_idx)

    context = {
        'posters': posters,
        'query': query,
        'paginator': paginator,
        'custom_range': custom_range,
    }

    return render(request, 'search.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# VIDEO PLAYER PAGE
# ─────────────────────────────────────────────────────────────────────────────

@login_required(login_url='user:login')
def player(request, slug):
    movie = get_object_or_404(Movie, slug=slug)

    try:
        poster = MoviePoster.objects.get(movie=movie)
    except MoviePoster.DoesNotExist:
        poster = None

    # ── Genre labels
    genre_qs = MovieGenre.objects.filter(movie=movie).select_related('genre')
    genre_labels = [mg.genre.label for mg in genre_qs]
    genre_display = ' | '.join(genre_labels[:3])

    # ── Watchlist status
    watchlist = False
    if request.user.is_authenticated:
        watchlist = Watchlist.objects.filter(user=request.user, slug=slug).exists()

    # ── More like this (same genres)
    more_like_this = []
    if len(genre_labels) >= 2:
        similar_genres = MovieGenre.objects.filter(
            Q(genre__label=genre_labels[0]) | Q(genre__label=genre_labels[1])
        ).exclude(movie=movie)[:48]
    elif len(genre_labels) == 1:
        similar_genres = MovieGenre.objects.filter(
            genre__label=genre_labels[0]
        ).exclude(movie=movie)[:48]
    else:
        similar_genres = []

    seen_slugs = set()
    for mg in similar_genres:
        if mg.movie.slug not in seen_slugs:
            try:
                more_like_this.append(MoviePoster.objects.get(movie=mg.movie))
                seen_slugs.add(mg.movie.slug)
            except MoviePoster.DoesNotExist:
                pass

    # ── Subscription plan
    plan = 'Null'
    is_premium_user = False
    try:
        sub = Subscription.objects.get(user=request.user)
        plan = sub.plan_label()
        is_premium_user = sub.is_premium
    except Subscription.DoesNotExist:
        pass

    # ── Rating
    rating = 0
    try:
        user_rating = UserRating.objects.get(user=request.user, movie=movie)
        rating = user_rating.rating
    except UserRating.DoesNotExist:
        pass

    # ── Watch progress (resume position)
    watch_progress = None
    try:
        watch_progress = WatchProgress.objects.get(user=request.user, movie=movie)
    except WatchProgress.DoesNotExist:
        pass

    # ── Reviews
    reviews = Review.objects.filter(movie=movie).select_related('user').order_by('-created_at')[:20]
    user_review = None
    try:
        user_review = Review.objects.get(user=request.user, movie=movie)
    except Review.DoesNotExist:
        pass

    avg_rating = movie.average_rating()
    review_count = movie.review_count()

    # ── Rating distribution
    rating_dist = {}
    for star in range(1, 6):
        count = Review.objects.filter(movie=movie, rating=star).count()
        rating_dist[star] = count

    # ── Increment watch count
    Movie.objects.filter(pk=movie.pk).update(watch_count=movie.watch_count + 1)

    context = {
        'movie': movie,
        'poster': poster,
        'type': 'Movies',
        'genre': genre_display,
        'genre_labels': genre_labels,
        'watchlist': watchlist,
        'moreLikeThis': more_like_this,
        'plan': str(plan),
        'is_premium_user': is_premium_user,
        'rating': rating,
        'watch_progress': watch_progress,
        'reviews': reviews,
        'user_review': user_review,
        'avg_rating': avg_rating,
        'review_count': review_count,
        'rating_dist': rating_dist,
    }

    return render(request, 'player.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# GENRE BROWSING
# ─────────────────────────────────────────────────────────────────────────────

def genre_page(request, genre_slug):
    """Browse movies by genre."""
    genre = get_object_or_404(Genre, slug=genre_slug)
    posters = MoviePoster.objects.filter(
        movie__movie_genres__genre=genre
    ).distinct().order_by('-movie__rating')

    page = request.GET.get('page', 1)
    paginator = Paginator(posters, 36)
    try:
        posters = paginator.page(page)
    except (PageNotAnInteger, EmptyPage):
        posters = paginator.page(1)

    return render(request, 'genre.html', {
        'genre': genre,
        'posters': posters,
        'paginator': paginator,
    })


# ─────────────────────────────────────────────────────────────────────────────
# ERROR HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

def pageNotFound(request, *args, **kwargs):
    return render(request, '404.html', status=404)

def serverError(request, *args, **kwargs):
    return render(request, '500.html', status=500)

def permissionDenied(request, *args, **kwargs):
    return render(request, '403.html', status=403)

def badRequest(request, *args, **kwargs):
    return render(request, '400.html', status=400)