from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from library.models import BorrowRequest


@receiver(pre_save, sender=BorrowRequest)
def capture_old_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._old_status = None
        return
    old_instance = BorrowRequest.objects.filter(pk=instance.pk).first()
    instance._old_status = old_instance.status if old_instance else None


@receiver(post_save, sender=BorrowRequest)
def sync_book_copies(sender, instance, created, **kwargs):
    if created:
        return

    old_status = getattr(instance, "_old_status", None)
    book = instance.book

    if old_status != BorrowRequest.Status.APPROVED and instance.status == BorrowRequest.Status.APPROVED:
        if book.available_copies > 0:
            book.available_copies -= 1
            book.save(update_fields=["available_copies"])

    if old_status == BorrowRequest.Status.APPROVED and instance.status == BorrowRequest.Status.RETURNED:
        book.available_copies += 1
        if book.available_copies > book.total_copies:
            book.available_copies = book.total_copies
        book.save(update_fields=["available_copies"])
