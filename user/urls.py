from django.urls import path
from . import views

app_name = 'user'

urlpatterns = [
    # ── Profile ──────────────────────────────────────────────────────────────
    path('profile/', views.profile, name='profile'),
    path('profile/update/', views.updateProfile, name='update-profile'),
    path('profile/<str:username>/', views.publicProfile, name='public-profile'),

    # ── Auth ──────────────────────────────────────────────────────────────────
    path('login/', views.userlogin, name='login'),
    path('logout/', views.userlogout, name='logout'),
    path('register/', views.userregister, name='register'),

    # ── Watchlist & History API ───────────────────────────────────────────────
    path('watchlist/', views.watchlist, name='watchlist'),
    path('add-history/', views.addHistory, name='add-history'),
    path('clear-history/', views.clearHistory, name='clear-history'),

    # ── Ratings (legacy) ──────────────────────────────────────────────────────
    path('user-rating/', views.userRating, name='user-rating'),

    # ── Watch Progress (custom video player) ─────────────────────────────────
    path('save-progress/', views.saveWatchProgress, name='save-progress'),
    path('get-progress/<slug:slug>/', views.getWatchProgress, name='get-progress'),

    # ── Reviews ───────────────────────────────────────────────────────────────
    path('review/<slug:slug>/', views.submitReview, name='submit-review'),
    path('review/edit/<int:review_id>/', views.editReview, name='edit-review'),
    path('review/delete/<int:review_id>/', views.deleteReview, name='delete-review'),
    path('review/helpful/<int:review_id>/', views.markReviewHelpful, name='review-helpful'),

    # ── Comments ──────────────────────────────────────────────────────────────
    path('comments/<slug:slug>/', views.getComments, name='get-comments'),
    path('comment/post/', views.postComment, name='post-comment'),
    path('comment/edit/<int:comment_id>/', views.editComment, name='edit-comment'),
    path('comment/delete/<int:comment_id>/', views.deleteComment, name='delete-comment'),
    path('comment/react/', views.reactToComment, name='react-comment'),
    path('comment/report/', views.reportComment, name='report-comment'),

    # ── Notifications ─────────────────────────────────────────────────────────
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/mark-read/', views.markNotificationsRead, name='mark-notifications-read'),
]