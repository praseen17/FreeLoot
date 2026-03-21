"""
FreeLoot User Views
Handles: auth, profile, watchlist, history, ratings, watch progress,
reviews, comments, reactions, reports, notifications.
"""

import json
import bleach
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.utils.timesince import timesince
from django.utils import timezone
from datetime import date, datetime

from base.models import MoviePoster, Movie
from user.models import (
    History, UserRating, Watchlist, Profile, WatchProgress,
    Review, ReviewHelpful, Comment, CommentReaction, CommentReport, Notification,
    REACTION_CHOICES
)
from plan.models import Subscription
from .forms import UserRegisterForm, UserProfileForm, UserPasswordChangeForm

import stripe
from django.conf import settings

# ─────────────────────────────────────────────────────────────────────────────
# ALLOWED HTML tags for bleach sanitization
# ─────────────────────────────────────────────────────────────────────────────

ALLOWED_TAGS = ['b', 'i', 'em', 'strong', 'p', 'br']
ALLOWED_ATTRS = {}


def sanitize(text):
    """Sanitize user-provided text to prevent XSS."""
    return bleach.clean(str(text), tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)


# ─────────────────────────────────────────────────────────────────────────────
# AUTH VIEWS
# ─────────────────────────────────────────────────────────────────────────────

def userlogin(request):
    if request.user.is_authenticated:
        return redirect('user:profile')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password1', '')

        try:
            User.objects.get(username=username)
        except User.DoesNotExist:
            messages.error(request, 'username')
            return redirect('user:login')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', '')
            return redirect(next_url if next_url else 'user:profile')
        else:
            messages.error(request, 'password')
            return redirect('user:login')

    return render(request, 'login.html')


def userlogout(request):
    logout(request)
    return redirect('base:home')


def userregister(request):
    if request.user.is_authenticated:
        return redirect('user:profile')

    form = UserRegisterForm()
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.username = user.username.lower()
            user.email = user.email.lower()
            user.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, 'Welcome to FreeLoot! 🎬')
            return redirect('user:profile')
        else:
            username = request.POST.get('username')
            email = request.POST.get('email')
            if User.objects.filter(username=username).exists():
                messages.error(request, 'username')
            elif User.objects.filter(email=email).exists():
                messages.error(request, 'email')

    return render(request, 'register.html', {'form': form})


# ─────────────────────────────────────────────────────────────────────────────
# PROFILE VIEWS
# ─────────────────────────────────────────────────────────────────────────────

@login_required(login_url='user:login')
def profile(request):
    user_profile = request.user.profile

    form1 = UserProfileForm(instance=user_profile)

    # Handle profile save
    if request.method == 'POST' and 'save' in request.POST:
        form1 = UserProfileForm(request.POST, request.FILES, instance=user_profile)
        username = request.POST.get('username', '').lower()
        email = request.POST.get('email', '').lower()

        # Check username uniqueness
        if user_profile.username != username and User.objects.filter(username=username).exists():
            messages.error(request, 'username')
            return redirect('user:profile')

        # Check email uniqueness
        if user_profile.email != email and User.objects.filter(email=email).exists():
            messages.error(request, 'password')
            return redirect('user:profile')

        if form1.is_valid():
            obj = form1.save(commit=False)
            obj.username = obj.username.lower() if obj.username else obj.username
            obj.email = obj.email.lower() if obj.email else obj.email
            obj.save()
            messages.success(request, 'Profile updated!')
            return redirect('user:profile')

    # Handle password change
    if request.method == 'POST' and 'change' in request.POST:
        form2 = UserPasswordChangeForm(request.user, request.POST)
        if form2.is_valid():
            form2save = form2.save()
            update_session_auth_hash(request, form2save)
            messages.success(request, 'Password changed successfully!')
            return redirect('user:profile')
        else:
            messages.error(request, 'old_password')
            return redirect('user:profile')

    form2 = UserPasswordChangeForm(request.user)

    # Watchlist
    watchlist_slugs = Watchlist.objects.filter(user=request.user).values_list('slug', flat=True)
    watchlist = MoviePoster.objects.filter(movie__slug__in=watchlist_slugs)

    # Watch History
    history_entries = History.objects.filter(user=request.user)
    dates = history_entries.values_list('date', flat=True).order_by('-date').distinct()
    history = []
    for i, d in enumerate(dates):
        day_movies = []
        for h in history_entries.filter(date=d):
            try:
                poster = MoviePoster.objects.get(movie__slug=h.slug)
                day_movies.append(poster)
            except MoviePoster.DoesNotExist:
                pass
        if day_movies:
            history.extend(day_movies)

    # Continue watching
    continue_watching = WatchProgress.objects.filter(
        user=request.user,
        completed=False,
        progress_seconds__gt=0,
    ).order_by('-updated_at')[:10]

    # Subscription
    plan = 'Null'
    created_date = '-- -- ----'
    expires_date = '-- -- ----'

    if Subscription.objects.filter(user=request.user).exists():
        sub = Subscription.objects.get(user=request.user)
        plan = sub.plan_label()

        if sub.started_at:
            created_date = sub.started_at.date()
        if sub.expires_at:
            expires_date = sub.expires_at.date()

    # Reviews written by user
    user_reviews = Review.objects.filter(user=request.user).select_related('movie').order_by('-created_at')[:5]

    # Notifications count
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    context = {
        'profile': user_profile,
        'form1': form1,
        'form2': form2,
        'watchlist': watchlist,
        'history': history,
        'date': dates,
        'plan': str(plan),
        'created': created_date,
        'current_period_end': expires_date,
        'continue_watching': continue_watching,
        'user_reviews': user_reviews,
        'unread_notifications': unread_count,
    }

    return render(request, 'profile.html', context)


@login_required(login_url='user:login')
def updateProfile(request):
    """AJAX endpoint for quick profile updates."""
    if request.method == 'POST':
        profile = request.user.profile
        data = json.loads(request.body)
        if 'bio' in data:
            profile.bio = sanitize(data['bio'])[:500]
        if 'favorite_genre' in data:
            profile.favorite_genre = data['favorite_genre'][:100]
        profile.save()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)


def publicProfile(request, username):
    """Public profile page — /profile/<username>/"""
    user = get_object_or_404(User, username=username)
    user_profile = user.profile
    reviews = Review.objects.filter(user=user).select_related('movie').order_by('-created_at')[:10]

    watchlist = []
    if user_profile.is_public_watchlist:
        slugs = Watchlist.objects.filter(user=user).values_list('slug', flat=True)
        watchlist = MoviePoster.objects.filter(movie__slug__in=slugs)

    context = {
        'view_profile': user_profile,
        'reviews': reviews,
        'watchlist': watchlist,
        'is_own_profile': request.user == user,
    }
    return render(request, 'public_profile.html', context)


# ─────────────────────────────────────────────────────────────────────────────
# WATCHLIST API
# ─────────────────────────────────────────────────────────────────────────────

@csrf_exempt
@login_required
def watchlist(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        try:
            slug = MoviePoster.objects.get(id=data['posterId']).movie.slug
            user_list = Watchlist.objects.filter(user=request.user)
            existing = user_list.filter(slug=slug).first()

            if existing:
                existing.delete()
                action = 'removed'
            else:
                Watchlist.objects.create(
                    user=request.user,
                    type=data.get('whatType', 'Movies'),
                    slug=slug,
                )
                action = 'added'

            return JsonResponse({'watchlist': 'success', 'action': action}, status=200)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)


# ─────────────────────────────────────────────────────────────────────────────
# HISTORY API
# ─────────────────────────────────────────────────────────────────────────────

@csrf_exempt
@login_required
def addHistory(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        try:
            slug = MoviePoster.objects.get(id=data['posterId']).movie.slug
            today = date.today()
            if not History.objects.filter(user=request.user, slug=slug, date=today).exists():
                History.objects.create(
                    user=request.user,
                    date=today,
                    type=data.get('whatType', 'Movies'),
                    slug=slug,
                )
        except Exception as e:
            print(f'[FreeLoot] addHistory error: {e}')
    return JsonResponse({'addHistory': 'success'}, status=200)


@csrf_exempt
@login_required
def clearHistory(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        try:
            slug = MoviePoster.objects.get(id=data['posterId']).movie.slug
            date_str = data['date']
            try:
                format_date = datetime.strptime(date_str, '%b %d, %Y').strftime('%Y-%m-%d')
            except ValueError:
                format_date = datetime.strptime(date_str, '%B %d, %Y').strftime('%Y-%m-%d')

            History.objects.filter(user=request.user, slug=slug, date=format_date).delete()
        except Exception as e:
            print(f'[FreeLoot] clearHistory error: {e}')
    return JsonResponse({'clearHistory': 'success'}, status=200)


# ─────────────────────────────────────────────────────────────────────────────
# LEGACY RATING API (kept for backward compatibility)
# ─────────────────────────────────────────────────────────────────────────────

@csrf_exempt
@login_required
def userRating(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        try:
            movie = MoviePoster.objects.get(id=data['posterId']).movie
            rating_obj, created = UserRating.objects.get_or_create(
                user=request.user,
                movie=movie,
                defaults={'rating': data.get('rate', 0), 'type': data.get('whatType', 'Movies')},
            )
            if not created:
                rating_obj.rating = data.get('rate', 0)
                rating_obj.save()
        except Exception as e:
            print(f'[FreeLoot] userRating error: {e}')
    return JsonResponse({'hello': 'success'}, status=200)


# ─────────────────────────────────────────────────────────────────────────────
# WATCH PROGRESS API — saves/loads video playback position
# ─────────────────────────────────────────────────────────────────────────────

@csrf_exempt
@login_required
def saveWatchProgress(request):
    """Save current video position every 30 seconds (called from player JS)."""
    if request.method == 'POST':
        data = json.loads(request.body)
        try:
            movie = Movie.objects.get(slug=data['slug'])
            progress, _ = WatchProgress.objects.get_or_create(
                user=request.user,
                movie=movie,
            )
            progress.progress_seconds = int(data.get('currentTime', 0))
            progress.total_seconds = int(data.get('duration', 0))
            progress.completed = data.get('completed', False)
            progress.save()
            return JsonResponse({'status': 'saved'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'POST required'}, status=405)


@login_required
def getWatchProgress(request, slug):
    """Return saved watch position for a movie (called when player loads)."""
    try:
        movie = Movie.objects.get(slug=slug)
        progress = WatchProgress.objects.get(user=request.user, movie=movie)
        return JsonResponse({
            'progress_seconds': progress.progress_seconds,
            'total_seconds': progress.total_seconds,
            'percentage': progress.progress_percentage(),
        })
    except (Movie.DoesNotExist, WatchProgress.DoesNotExist):
        return JsonResponse({'progress_seconds': 0, 'total_seconds': 0, 'percentage': 0})


# ─────────────────────────────────────────────────────────────────────────────
# REVIEWS API
# ─────────────────────────────────────────────────────────────────────────────

@login_required(login_url='user:login')
def submitReview(request, slug):
    """Submit or update a review for a movie."""
    movie = get_object_or_404(Movie, slug=slug)

    if request.method == 'POST':
        rating = int(request.POST.get('rating', 0))
        title = sanitize(request.POST.get('title', ''))[:255]
        body = sanitize(request.POST.get('body', ''))

        if not (1 <= rating <= 5):
            messages.error(request, 'Please select a rating between 1 and 5 stars.')
            return redirect('base:player', slug=slug)

        if len(body.strip()) < 10:
            messages.error(request, 'Your review must be at least 10 characters.')
            return redirect('base:player', slug=slug)

        review, created = Review.objects.get_or_create(
            user=request.user,
            movie=movie,
            defaults={'rating': rating, 'title': title, 'body': body},
        )

        if not created:
            review.rating = rating
            review.title = title
            review.body = body
            review.save()
            messages.success(request, 'Your review has been updated!')
        else:
            messages.success(request, 'Thanks for your review! 🎬')

    return redirect('base:player', slug=slug)


@login_required(login_url='user:login')
def editReview(request, review_id):
    """Edit an existing review via AJAX."""
    review = get_object_or_404(Review, id=review_id, user=request.user)
    if request.method == 'POST':
        data = json.loads(request.body)
        review.rating = int(data.get('rating', review.rating))
        review.title = sanitize(data.get('title', review.title))[:255]
        review.body = sanitize(data.get('body', review.body))
        review.save()
        return JsonResponse({'status': 'updated', 'rating': review.rating, 'body': review.body})
    return JsonResponse({'error': 'POST required'}, status=405)


@login_required(login_url='user:login')
def deleteReview(request, review_id):
    """Delete a user's own review."""
    review = get_object_or_404(Review, id=review_id, user=request.user)
    review.delete()
    messages.success(request, 'Review deleted.')
    return redirect(request.META.get('HTTP_REFERER', '/'))


@csrf_exempt
@login_required
def markReviewHelpful(request, review_id):
    """Toggle 'helpful' vote on a review."""
    review = get_object_or_404(Review, id=review_id)
    if review.user == request.user:
        return JsonResponse({'error': 'Cannot vote on own review'}, status=400)

    vote, created = ReviewHelpful.objects.get_or_create(user=request.user, review=review)
    if not created:
        vote.delete()
        review.helpful_count = max(0, review.helpful_count - 1)
        action = 'removed'
    else:
        review.helpful_count += 1
        action = 'added'
    review.save()

    return JsonResponse({'status': action, 'count': review.helpful_count})


# ─────────────────────────────────────────────────────────────────────────────
# COMMENTS API
# ─────────────────────────────────────────────────────────────────────────────

def serialize_comment(comment, request_user=None):
    """Convert a Comment to a JSON-serializable dict."""
    return {
        'id': comment.id,
        'user': comment.user.username,
        'initials': comment.user.profile.get_initials() if hasattr(comment.user, 'profile') else comment.user.username[0].upper(),
        'avatar_color': comment.user.profile.get_avatar_color() if hasattr(comment.user, 'profile') else '#e50914',
        'body': comment.body,
        'created_at': timesince(comment.created_at) + ' ago',
        'is_edited': comment.is_edited,
        'is_deleted': comment.is_deleted,
        'is_hidden': comment.is_hidden,
        'report_count': comment.report_count,
        'is_own': request_user and (comment.user == request_user),
        'reactions': comment.get_reaction_counts(),
        'reply_count': comment.replies.filter(is_deleted=False).count(),
        'contains_spoiler': comment.contains_spoiler(),
    }


@login_required(login_url='user:login')
def getComments(request, slug):
    """Return top-level comments for a movie as JSON."""
    movie = get_object_or_404(Movie, slug=slug)
    sort_by = request.GET.get('sort', 'newest')
    page = int(request.GET.get('page', 1))
    per_page = 10

    qs = Comment.objects.filter(movie=movie, parent=None, is_deleted=False).select_related('user')

    if sort_by == 'oldest':
        qs = qs.order_by('created_at')
    elif sort_by == 'top':
        # Sort by total reactions (most liked first)
        from django.db.models import Count
        qs = qs.annotate(reaction_count=Count('reactions')).order_by('-reaction_count', '-created_at')
    else:
        qs = qs.order_by('-created_at')

    total = qs.count()
    start = (page - 1) * per_page
    end = start + per_page
    comments = qs[start:end]

    data = []
    for c in comments:
        c_data = serialize_comment(c, request.user)
        # Get replies (2 levels max)
        replies = c.replies.filter(is_deleted=False).order_by('created_at')[:5]
        c_data['replies'] = [serialize_comment(r, request.user) for r in replies]
        data.append(c_data)

    return JsonResponse({
        'comments': data,
        'total': total,
        'has_more': end < total,
    })


@csrf_exempt
@login_required
def postComment(request):
    """Submit a new comment or reply via AJAX."""
    if request.method == 'POST':
        data = json.loads(request.body)
        movie = get_object_or_404(Movie, slug=data.get('slug'))
        body = sanitize(data.get('body', '')).strip()

        if len(body) < 1:
            return JsonResponse({'error': 'Comment cannot be empty'}, status=400)

        parent = None
        if data.get('parent_id'):
            try:
                parent = Comment.objects.get(id=data['parent_id'], movie=movie)
                # Only allow 2 levels deep
                if parent.parent is not None:
                    parent = parent.parent
            except Comment.DoesNotExist:
                pass

        comment = Comment.objects.create(
            user=request.user,
            movie=movie,
            parent=parent,
            body=body,
        )

        # Notify parent comment author if it's a reply
        if parent and parent.user != request.user:
            Notification.objects.create(
                user=parent.user,
                notification_type='reply',
                title='New reply to your comment',
                message=f'{request.user.username} replied to your comment on {movie.title}',
                link=f'/player/{movie.slug}/',
            )

        return JsonResponse({'status': 'success', 'comment': serialize_comment(comment, request.user)})
    return JsonResponse({'error': 'POST required'}, status=405)


@csrf_exempt
@login_required
def editComment(request, comment_id):
    """Edit user's own comment."""
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    if request.method == 'POST':
        data = json.loads(request.body)
        new_body = sanitize(data.get('body', '')).strip()
        if not new_body:
            return JsonResponse({'error': 'Comment cannot be empty'}, status=400)
        comment.body = new_body
        comment.is_edited = True
        comment.save()
        return JsonResponse({'status': 'updated', 'body': comment.body})
    return JsonResponse({'error': 'POST required'}, status=405)


@csrf_exempt
@login_required
def deleteComment(request, comment_id):
    """Soft-delete a user's own comment."""
    comment = get_object_or_404(Comment, id=comment_id, user=request.user)
    comment.is_deleted = True
    comment.body = '[Comment removed]'
    comment.save()
    return JsonResponse({'status': 'deleted'})


@csrf_exempt
@login_required
def reactToComment(request):
    """Toggle emoji reaction to a comment."""
    if request.method == 'POST':
        data = json.loads(request.body)
        comment = get_object_or_404(Comment, id=data.get('comment_id'))
        reaction_type = data.get('reaction', '👍')

        # Validate reaction type
        valid = [r[0] for r in REACTION_CHOICES]
        if reaction_type not in valid:
            return JsonResponse({'error': 'Invalid reaction'}, status=400)

        reaction, created = CommentReaction.objects.get_or_create(
            user=request.user,
            comment=comment,
            reaction_type=reaction_type,
        )
        if not created:
            reaction.delete()
            action = 'removed'
        else:
            action = 'added'

        return JsonResponse({'status': action, 'counts': comment.get_reaction_counts()})
    return JsonResponse({'error': 'POST required'}, status=405)


@csrf_exempt
@login_required
def reportComment(request):
    """Report a comment for moderation."""
    if request.method == 'POST':
        data = json.loads(request.body)
        comment = get_object_or_404(Comment, id=data.get('comment_id'))

        if comment.user == request.user:
            return JsonResponse({'error': 'Cannot report own comment'}, status=400)

        _, created = CommentReport.objects.get_or_create(
            reporter=request.user,
            comment=comment,
            defaults={
                'reason': data.get('reason', 'other'),
                'description': sanitize(data.get('description', ''))[:500],
            },
        )

        if not created:
            return JsonResponse({'error': 'Already reported'}, status=400)

        # Increment report count on comment
        comment.report_count += 1
        # Auto-hide if report threshold reached
        if comment.report_count >= 5:
            comment.is_hidden = True
        comment.save()

        # TODO: Send email to admin if threshold hit

        return JsonResponse({'status': 'reported'})
    return JsonResponse({'error': 'POST required'}, status=405)


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────

@login_required(login_url='user:login')
def notifications(request):
    """Full notifications page."""
    all_notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    # Mark all as read when viewing the page
    all_notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'notifications.html', {'notifications': all_notifications})


@csrf_exempt
@login_required
def markNotificationsRead(request):
    """Mark all or specific notifications as read."""
    if request.method == 'POST':
        data = json.loads(request.body)
        if data.get('all'):
            Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        elif data.get('id'):
            Notification.objects.filter(user=request.user, id=data['id']).update(is_read=True)
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'error': 'POST required'}, status=405)