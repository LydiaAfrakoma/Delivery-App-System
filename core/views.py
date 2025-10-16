

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Category, Vendor, MenuItem, Order, OrderItem, Rating
from .forms import RatingForm
from decimal import Decimal
import logging

# Get logger for the 'core' app
logger = logging.getLogger('core')

def home(request):
    categories = Category.objects.all()
    query = request.GET.get('q')
    if query:
        vendors = Vendor.objects.filter(name__icontains=query)
        return render(request, 'home.html', {'categories': categories, 'vendors': vendors, 'query': query})
    return render(request, 'home.html', {'categories': categories})

def category_vendors(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    vendors = Vendor.objects.filter(category=category)
    return render(request, 'vendors.html', {'category': category, 'vendors': vendors})

def vendor_menu(request, vendor_id):
    vendor = get_object_or_404(Vendor, id=vendor_id)
    menu = MenuItem.objects.filter(vendor=vendor)
    return render(request, 'menu.html', {'vendor': vendor, 'menu': menu})

@login_required
def add_to_cart(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    cart = request.session.get('cart', {})
    
    # Handle legacy list-based cart
    if isinstance(cart, list):
        new_cart = {}
        for entry in cart:
            item_id_str = str(entry['item'])
            new_cart[item_id_str] = {
                'item': entry['item'],
                'quantity': entry.get('quantity', 1),
                'price': entry.get('price', float(item.price))
            }
        cart = new_cart
    
    item_id_str = str(item.id)
    if item_id_str in cart:
        cart[item_id_str]['quantity'] += 1
    else:
        cart[item_id_str] = {'item': item.id, 'quantity': 1, 'price': float(item.price)}
    
    request.session['cart'] = cart
    request.session.modified = True
    messages.success(request, f'{item.name} added to cart!')
    return redirect('vendor_menu', vendor_id=item.vendor.id)

@login_required
def cart_view(request):
    cart = request.session.get('cart', {})
    if isinstance(cart, list):
        new_cart = {}
        for entry in cart:
            item_id_str = str(entry['item'])
            new_cart[item_id_str] = {
                'item': entry['item'],
                'quantity': entry.get('quantity', 1),
                'price': entry.get('price', float(MenuItem.objects.get(id=entry['item']).price))
            }
        cart = new_cart
        request.session['cart'] = cart
        request.session.modified = True
    
    if not cart:
        messages.info(request, 'Your cart is empty.')
        return render(request, 'cart.html', {'cart_items': [], 'total': 0})
    
    items = []
    total = 0
    for item_id, item_data in cart.items():
        item = MenuItem.objects.get(id=item_data['item'])
        subtotal = float(item_data['quantity']) * float(item_data['price'])
        items.append({
            'item': item,
            'quantity': item_data['quantity'],
            'subtotal': subtotal
        })
        total += subtotal
    
    return render(request, 'cart.html', {'cart_items': items, 'total': total})

@login_required
def checkout(request):
    cart = request.session.get('cart', {})
    if isinstance(cart, list):
        new_cart = {}
        for entry in cart:
            item_id_str = str(entry['item'])
            new_cart[item_id_str] = {
                'item': entry['item'],
                'quantity': entry.get('quantity', 1),
                'price': entry.get('price', float(MenuItem.objects.get(id=entry['item']).price))
            }
        cart = new_cart
        request.session['cart'] = cart
        request.session.modified = True
    
    if not cart:
        messages.error(request, 'Your cart is empty. Add items before checkout.')
        return redirect('cart')
    
    # Pass cart_items for display in checkout.html
    items = []
    total = 0
    for item_id, item_data in cart.items():
        item = MenuItem.objects.get(id=item_data['item'])
        subtotal = float(item_data['quantity']) * float(item_data['price'])
        items.append({
            'item': item,
            'quantity': item_data['quantity'],
            'subtotal': subtotal
        })
        total += subtotal
    
    if request.method == 'POST':
        payment_method = request.POST['payment_method']
        delivery_type = request.POST['delivery_type']
        if delivery_type == 'Pick Up':
            address = ''  # No address needed for pick up
        else:
            address = request.POST.get('address', '') 
            if not address:
                messages.error(request, 'Please provide a delivery address.')
                return render(request, 'checkout.html', {'cart_items': items, 'total': total})
         #Handle payment   
        if payment_method == 'Payment by Card':
            card_number = request.POST.get('card_number', '')
            expiry_date = request.POST.get('expiry_date', '')
            cvv = request.POST.get('cvv', '')
            # Placeholder: Validate card details (do not store)
            if not (card_number and expiry_date and cvv):
                messages.error(request, 'Please provide all card details.')
                return render(request, 'checkout.html', {'cart_items': items, 'total': total})
            # Simulate payment processing (replace with Paystack integration later)
            #print(f"Card Details: Number={card_number}, Expiry={expiry_date}, CVV={cvv}")
            logger.info(f"Card Details: Number={card_number}, Expiry={expiry_date}, CVV={cvv}")
        elif payment_method in ['MTN MoMo', 'Vodafone Cash']:
            momo_phone = request.POST.get('momo_phone', '')
            if not momo_phone:
                messages.error(request, 'MoMo phone number is required.')
                return render(request, 'checkout.html', {'cart_items': items, 'total': total})
            logger.info(f"MoMo Paymnt: {payment_method} Phone={momo_phone}")
        else:
            momo_phone = ''  # Not needed for Pay on Delivery
            
#             from paystackapi.transaction import Transaction
# # Initialize payment with Paystack
# transaction = Transaction.initialize(
#     amount=int(total * 100),  # Convert to kobo
#     email=request.user.email,
#     reference=f"order_{order.id}"
#)
        
        
        order = Order.objects.create(
            user=request.user,
            full_name=request.POST['full_name'],
            address=address,
            phone=request.POST['phone'],
            payment_method=payment_method,
            delivery_type=delivery_type  # Store delivery option
        )
        for item_id, item_data in cart.items():
            item = MenuItem.objects.get(id=item_data['item'])
            OrderItem.objects.create(
                order=order,
                item=item,
                quantity=item_data['quantity']
            )
        order.status = 'Confirmed'
        order.save()  # Triggers email to console
        # Explicitly clear cart
        request.session['cart'] = {}  #clear  cart
        request.session.modified = True
        messages.success(request, 'Order placed successfully!')
        logger.info(f"Order #{order.id} placed by {request.user.username} : {delivery_type}, {payment_method}")
        return redirect('rate_order', order_id=order.id)
    
    return render(request, 'checkout.html', {'cart_items': items, 'total': total})

@login_required
def remove_from_cart(request, item_id):
    cart = request.session.get('cart', {})
    item_id_str = str(item_id)
    if item_id_str in cart:
        del cart[item_id_str]
        request.session['cart'] = cart
        request.session.modified = True
        messages.success(request, 'Item removed from cart!')
    return redirect('cart')

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, f'Account created for {username}!')
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    messages.success(request, 'Logged out successfully!')
    return redirect('home')

@login_required
def rate_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        messages.error(request, 'Order not found or you are not authorized to rate it.')
        return redirect('home')
    
    if Rating.objects.filter(order=order).exists():
        messages.error(request, 'You have already rated this order.')
        return redirect('home')
    
    if request.method == 'POST':
        form = RatingForm(request.POST)
        if form.is_valid():
            Rating.objects.create(
                order=order,
                user=request.user,
                delivery_rating=form.cleaned_data['delivery_rating'],
                delivery_person_rating=form.cleaned_data['delivery_person_rating'],
                food_taste_rating=form.cleaned_data['food_taste_rating'],
                feedback=form.cleaned_data['feedback']
            )
            messages.success(request, 'Thank you for your feedback!')
            return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = RatingForm()
    return render(request, 'rate.html', {'form': form, 'order': order})







# #from django.shortcuts import render

# # Create your views here.
# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth import authenticate, login, logout
# from django.contrib.auth.forms import UserCreationForm
# from django.contrib import messages
# from django.contrib.auth.decorators import login_required
# from .models import Category, Vendor, MenuItem, Order, OrderItem, Rating
# from .forms import RatingForm  # Create this form below
# from decimal import Decimal

# def home(request):
#     categories = Category.objects.all()
#     query = request.GET.get('q')
#     if query:
#         vendors = Vendor.objects.filter(name__icontains=query)
#         return render(request, 'home.html', {'categories': categories, 'vendors': vendors, 'query': query})
#     return render(request, 'home.html', {'categories': categories})

# def category_vendors(request, category_id):
#     category = get_object_or_404(Category, id=category_id)
#     vendors = Vendor.objects.filter(category=category)
#     return render(request, 'vendors.html', {'category': category, 'vendors': vendors})

# def vendor_menu(request, vendor_id):
#     vendor = get_object_or_404(Vendor, id=vendor_id)
#     menu = MenuItem.objects.filter(vendor=vendor)
#     return render(request, 'menu.html', {'vendor': vendor, 'menu': menu})

# @login_required
# def add_to_cart(request, item_id):
#     item = get_object_or_404(MenuItem, id=item_id)
#     # Simple session-based cart for demo
#     cart = request.session.get('cart', {})
    
#     # Handle legacy list-based cart
#     if isinstance(cart, list):
#         # Convert list to dict
#         new_cart = {}
#         for entry in cart:
#             item_id_str = str(entry['item'])
#             new_cart[item_id_str] = {
#                 'item': entry['item'],
#                 'quantity': entry.get('quantity', 1),
#                 'price': entry.get('price', float(item.price))
#             }
#         cart = new_cart
        
#     #cart.append(item.id)
#     item_id_str = str(item.id)
#     if item_id_str in cart:
#         cart[item_id_str]['quantity'] += 1
#     else:
#         cart[item_id_str] = {'item': item.id, 'quantity': 1, 'price': float(item.price)}
#     request.session['cart'] = cart
#     request.session.modified = True  # Ensure session saves
#     messages.success(request, f'{item.name} added to cart!')
#     return redirect('vendor_menu', vendor_id=item.vendor.id)

# @login_required
# def cart_view(request):
#     cart = request.session.get('cart', {})
#     if isinstance(cart, list):
#         # Convert list to dict if needed
#         new_cart = {}
#         for entry in cart:
#             item_id_str = str(entry['item'])
#             new_cart[item_id_str] = {
#                 'item': entry['item'],
#                 'quantity': entry.get('quantity', 1),
#                 'price': entry.get('price', float(MenuItem.objects.get(id=entry['item']).price))
#             }
#         cart = new_cart
#         request.session['cart'] = cart
#         request.session.modified = True
        
#     if not cart:
#         messages.info(request, 'Your cart is empty.')
#         return render(request, 'cart.html', {'cart': {}, 'total': 0})
    
#     items = []
#     total = 0
#     for item_data in cart.values():
#         item = MenuItem.objects.get(id=item_data['item'])
#         subtotal = float(item_data['quantity']) * float(item.price)
#         items.append({
#             'item': item,
#             'quantity': item_data['quantity'],
#             'subtotal': subtotal
#         })
#         total += subtotal
    
#     return render(request, 'cart.html', {'cart_items': items, 'total': total})

# @login_required
# def checkout(request):
#     cart = request.session.get('cart', {})
#     if isinstance(cart, list):
#         # Convert list to dict
#         new_cart = {}
#         for entry in cart:
#             item_id_str = str(entry['item'])
#             new_cart[item_id_str] = {
#                 'item': entry['item'],
#                 'quantity': entry.get('quantity', 1),
#                 'price': entry.get('price', float(MenuItem.objects.get(id=entry['item']).price))
#             }
#         cart = new_cart
#         request.session['cart'] = cart
#         request.session.modified = True
        
#     if not cart:
#         messages.error(request, 'Your cart is empty. Add items before checkout.')
#         return redirect('cart')
    
#     if request.method == 'POST':
#         order = Order.objects.create(
#             user=request.user,
#             address=request.POST['address'],
#             phone=request.POST['phone'],
#             payment_method=request.POST['payment_method']
#         )
#         for item_id, item_data in cart.items():
#             item = MenuItem.objects.get(id=item_data['item'])
#             OrderItem.objects.create(
#                 order=order,
#                 item=item,
#                 quantity=item_data['quantity']
#             )
#         order.status = 'Confirmed'
#         order.save()  # Triggers email
#         del request.session['cart'] #clears cart
#         request.session.modified = True
#         messages.success(request, 'Order placed successfully!')
#         return redirect('rate_order', order_id=order.id)
    
#     return render(request, 'checkout.html')

# @login_required
# def rate_order(request, order_id):
#     order = get_object_or_404(Order, id=order_id, user=request.user)
#     if request.method == 'POST':
#         form = RatingForm(request.POST)
#         if form.is_valid():
#              Rating.objects.create(
#                 order=order,
#                 delivery_rating=form.cleaned_data['delivery_rating'],
#                 food_rating=form.cleaned_data['food_rating'],
#                 comment=form.cleaned_data['comment']
#              )
#              messages.success(request, 'Thank you for your feedback!')
#              return redirect('home')
#     else:
#         form = RatingForm()
#     return render(request, 'rate.html', {'form': form, 'order': order})

# @login_required
# def clear_cart(request):
#     if 'cart' in request.session:
#         del request.session['cart']
#         request.session.modified = True
#         messages.success(request, 'Cart cleared!')
#     return redirect('home')

# def register(request):
#     if request.method == 'POST':
#         form = UserCreationForm(request.POST)
#         if form.is_valid():
#             form.save()
#             username = form.cleaned_data.get('username')
#             password = form.cleaned_data.get('password1')
#             user = authenticate(username=username, password=password)
#             login(request, user)
#             messages.success(request, f'Account created for {username}!')
#             return redirect('home')
#     else:
#         form = UserCreationForm()
#     return render(request, 'register.html', {'form': form})

# def user_login(request):
#     if request.method == 'POST':
#         username = request.POST['username']
#         password = request.POST['password']
#         user = authenticate(request, username=username, password=password)
#         if user is not None:
#             login(request, user)
#             messages.success(request, f'Welcome back, {username}!')
#             return redirect('home')
#         else:
#             messages.error(request, 'Invalid username or password.')
#     return render(request, 'login.html')

# def user_logout(request):
#     logout(request)
#     messages.success(request, 'Logged out successfully!')
#     return redirect('home')









