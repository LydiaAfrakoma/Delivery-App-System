from django.db import models

# Create your models here.
from django.contrib.auth.models import User
from django.core.mail import send_mail

class Category(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='categories/', default='placeholder.jpg')

    def __str__(self):
        return self.name

class Vendor(models.Model):
    name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='vendors/', default='placeholder.jpg')

    def __str__(self):
        return self.name

class MenuItem(models.Model):
    name = models.CharField(max_length=100)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='menu/', default='placeholder.jpg')
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100, default='') 
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    #payment_method = models.CharField(max_length=50, choices=[('card', 'Card'), ('delivery', 'On Delivery')])
    payment_method = models.CharField(max_length=50)
    delivery_type = models.CharField(max_length=20, default='Delivery')
    status = models.CharField(max_length=50, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.id} by {self.user.username} ({self.delivery_type})"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.status == 'Confirmed':
            send_mail(
                'Order Confirmation',
                f'Your order #{self.id} has been confirmed and is on its way to be delivered.',
                'admin@glovo_gh.com',
                [self.user.email],
                fail_silently=False,
            )

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    def __str__(self):
        return f"{self.quantity} x {self.item.name} for Order {self.order.id}"

class Rating(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    order = models.OneToOneField(Order, on_delete=models.CASCADE)
    delivery_rating = models.IntegerField(null=True)
    delivery_person_rating = models.IntegerField(null=True)
    food_taste_rating = models.IntegerField(null=True)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    def __str__(self):
        return f"Rating for Order {self.order.id}"
    # delivery_service = models.IntegerField(choices=[(i, i) for i in range(1, 6)], default=3)
    # delivery_person = models.IntegerField(choices=[(i, i) for i in range(1, 6)], default=3)
    # food_taste = models.IntegerField(choices=[(i, i) for i in range(1, 6)], default=3)
    # feedback = models.TextField(blank=True)