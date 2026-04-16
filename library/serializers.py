from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers

from library.models import Author, Book, BookReview, BorrowRequest, Genre, User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "role")

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "name", "bio")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name")


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ("id", "title", "author", "genres", "isbn", "available_copies", "total_copies")

    def validate(self, attrs):
        available_copies = attrs.get("available_copies", getattr(self.instance, "available_copies", 0))
        total_copies = attrs.get("total_copies", getattr(self.instance, "total_copies", 0))
        if available_copies > total_copies:
            raise serializers.ValidationError("available_copies cannot be greater than total_copies.")
        return attrs


class BookDetailSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    genres = GenreSerializer(many=True, read_only=True)

    class Meta:
        model = Book
        fields = ("id", "title", "author", "genres", "isbn", "available_copies", "total_copies")


class BorrowRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = BorrowRequest
        fields = ("id", "book", "user", "status", "requested_at", "approved_at", "returned_at")
        read_only_fields = ("status", "requested_at", "approved_at", "returned_at", "user")

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class BorrowRequestListSerializer(serializers.ModelSerializer):
    book = BookDetailSerializer(read_only=True)

    class Meta:
        model = BorrowRequest
        fields = ("id", "book", "status", "requested_at", "approved_at", "returned_at")


class BorrowStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = BorrowRequest
        fields = ("status",)

    def update(self, instance, validated_data):
        new_status = validated_data.get("status", instance.status)
        if new_status == BorrowRequest.Status.APPROVED:
            if instance.book.available_copies <= 0:
                raise serializers.ValidationError("No copies available right now.")
            instance.approved_at = timezone.now()
        if new_status == BorrowRequest.Status.RETURNED:
            instance.returned_at = timezone.now()
        instance.status = new_status
        instance.save()
        return instance


class BookReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = BookReview
        fields = ("id", "user", "book", "rating", "comment", "created_at")
        read_only_fields = ("user", "created_at", "book")
        validators = []

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        book = self.context["book"]
        if BookReview.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError("You already reviewed this book.")
        validated_data["user"] = user
        validated_data["book"] = book
        return super().create(validated_data)


class BookReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookReview
        fields = ("rating", "comment")

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        book = self.context["book"]
        if BookReview.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError("You already reviewed this book.")
        return BookReview.objects.create(user=user, book=book, **validated_data)
