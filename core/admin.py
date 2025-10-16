from django.contrib import admin

# Register your models here.
#from django.contrib import admin
from .models import Category, Vendor, MenuItem, Order, OrderItem, Rating

admin.site.register(Category)
admin.site.register(Vendor)
admin.site.register(MenuItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Rating)