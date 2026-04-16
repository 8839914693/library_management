from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from library.models import Author, Book, BookReview, BorrowRequest, Genre
from library.permissions import IsLibrarian, IsOwnerOrReadOnly, IsStudent
from library.serializers import (
    AuthorSerializer,
    BookDetailSerializer,
    BookReviewCreateSerializer,
    BookReviewSerializer,
    BookSerializer,
    BorrowRequestListSerializer,
    BorrowRequestSerializer,
    BorrowStatusSerializer,
    GenreSerializer,
    RegisterSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all().select_related("author").prefetch_related("genres")
    filterset_fields = ("author", "genres")
    search_fields = ("title", "isbn")
    ordering_fields = ("title", "available_copies")
    filter_backends = (DjangoFilterBackend, SearchFilter, OrderingFilter)

    def get_serializer_class(self):
        if self.action in ("retrieve",):
            return BookDetailSerializer
        return BookSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        title = self.request.query_params.get("title")
        if title:
            queryset = queryset.filter(title__icontains=title)
        return queryset

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsLibrarian()]
        return [AllowAny()]


class AuthorListCreateView(generics.ListCreateAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsLibrarian()]
        return [AllowAny()]


class GenreListCreateView(generics.ListCreateAPIView):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsLibrarian()]
        return [AllowAny()]


class BorrowRequestThrottle(UserRateThrottle):
    rate = "5/day"


class BorrowRequestViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = BorrowRequest.objects.all().select_related("book", "book__author").prefetch_related("book__genres")
    throttle_classes = [BorrowRequestThrottle]

    def get_serializer_class(self):
        if self.action == "list":
            return BorrowRequestListSerializer
        return BorrowRequestSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsStudent()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.role == user.Role.LIBRARIAN:
            return self.queryset
        return self.queryset.filter(user=user)

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated, IsLibrarian])
    def approve(self, request, pk=None):
        borrow_request = self.get_object()
        serializer = BorrowStatusSerializer(
            borrow_request,
            data={"status": BorrowRequest.Status.APPROVED},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Borrow request approved."})

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated, IsLibrarian])
    def reject(self, request, pk=None):
        borrow_request = self.get_object()
        serializer = BorrowStatusSerializer(
            borrow_request,
            data={"status": BorrowRequest.Status.REJECTED},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Borrow request rejected."})

    @action(detail=True, methods=["patch"], permission_classes=[IsAuthenticated], url_path="return")
    def return_request(self, request, pk=None):
        borrow_request = self.get_object()
        if request.user.role == request.user.Role.STUDENT and borrow_request.user_id != request.user.id:
            return Response({"detail": "You can return only your own requests."}, status=status.HTTP_403_FORBIDDEN)
        serializer = BorrowStatusSerializer(
            borrow_request,
            data={"status": BorrowRequest.Status.RETURNED},
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Book marked as returned."})


class BookReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = BookReviewSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        book_id = self.kwargs["book_id"]
        return BookReview.objects.filter(book_id=book_id).select_related("user")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return BookReviewCreateSerializer
        return BookReviewSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        book = get_object_or_404(Book, id=self.kwargs["book_id"])
        context["book"] = book
        return context

    @swagger_auto_schema(
        request_body=BookReviewCreateSerializer,
        responses={201: BookReviewSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class BookReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BookReviewSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        return BookReview.objects.filter(book_id=self.kwargs["book_id"]).select_related("user")
