from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from library.views import (
    AuthorListCreateView,
    BookReviewDetailView,
    BookReviewListCreateView,
    BookViewSet,
    BorrowRequestViewSet,
    GenreListCreateView,
    RegisterView,
)

router = DefaultRouter()
router.register("books", BookViewSet, basename="book")
router.register("borrow", BorrowRequestViewSet, basename="borrow")

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("authors/", AuthorListCreateView.as_view(), name="author-list-create"),
    path("genres/", GenreListCreateView.as_view(), name="genre-list-create"),
    path("books/<int:book_id>/reviews/", BookReviewListCreateView.as_view(), name="book-reviews"),
    path("books/<int:book_id>/reviews/<int:pk>/", BookReviewDetailView.as_view(), name="book-review-detail"),
    path("", include(router.urls)),
]
