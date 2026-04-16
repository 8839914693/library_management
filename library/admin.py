from django.contrib import admin

from library.models import Author, Book, BookReview, BorrowRequest, Genre, User

admin.site.register(User)
admin.site.register(Author)
admin.site.register(Genre)
admin.site.register(Book)
admin.site.register(BorrowRequest)
admin.site.register(BookReview)
