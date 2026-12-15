from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.contrib.auth import logout, authenticate, login, update_session_auth_hash
from django.contrib import messages
from .models import Product, Category, Supplier, Customer, Sale, SaleItem, Purchase, PurchaseItem, StoreSetting, StockMovement
from django.db.models import Q
from django.db import transaction
from django.db.models import ProtectedError
import json
from decimal import Decimal



from django.contrib.auth.models import User
from django.utils import timezone
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from .models import Product, Category, Customer

def dashboard_view(request):
    today = timezone.now().date()
  
    sales = Sale.objects.all()
    today_sales_list = sales.filter(sale_date__date=today)
    

    today_sales = today_sales_list.count()
    today_revenue = today_sales_list.aggregate(total=Sum('total_amount'))['total'] or 0
    
   
    monthly_revenue = sales.filter(sale_date__year=today.year, sale_date__month=today.month).aggregate(total=Sum('total_amount'))['total'] or 0
    
  
    recent_sales = sales.order_by('-sale_date')[:5]

    low_stock_products = Product.objects.filter(quantity__lte=5)
    low_stock_count = low_stock_products.count()

    categories = Category.objects.all()
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()

    can_view_financials = request.user.is_superuser

    context = {
        'categories': categories,
        'total_products': total_products,
        'total_customers': total_customers,
        'today_sales': today_sales,
        'today_revenue': today_revenue,
        'monthly_revenue': monthly_revenue,
        'recent_sales': recent_sales,
        'low_stock_products': low_stock_products,
        'low_stock_count': low_stock_count,
        'can_view_financials': can_view_financials,
    }

    return render(request, 'inventory/dashboard.html', context)


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'registration/login.html')
    else:
        return render(request, 'registration/login.html')

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful. Welcome!')
            return redirect('dashboard')
        else:
            # Form is invalid, render the page with the form containing errors
            return render(request, 'registration/register.html', {'form': form})
    else:
        # For a GET request, just show the blank form
        form = UserCreationForm()
        return render(request, 'registration/register.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')

def products_list_view(request):
    products = Product.objects.all()

    total_products = products.count()
    low_stock_count = products.filter(quantity__lte=5).count()

    context = {
        'products': products,
        'total_products': total_products,
        'low_stock_count': low_stock_count,
    }

    return render(request, 'inventory/products_list.html', context)


def product_add_view(request):
    if request.method == 'POST':
        try:
            # Extract data from the form
            name = request.POST.get('name')
            sku = request.POST.get('sku')
            category_id = request.POST.get('category')
            supplier_id = request.POST.get('supplier')
            description = request.POST.get('description')
            quantity = request.POST.get('quantity', 0)
            unit_price = request.POST.get('unit_price')
            reorder_level = request.POST.get('reorder_level', 10)
            image = request.FILES.get('image')

            # Validate required fields
            if not all([name, sku, category_id, unit_price]):
                messages.error(request, "Please fill in all required fields.")
                return redirect('product_add')

            # Get related objects
            category = Category.objects.get(id=category_id)
            supplier = Supplier.objects.get(id=supplier_id) if supplier_id else None

            # Create and save the new product
            Product.objects.create(
                name=name,
                sku=sku,
                category=category,
                supplier=supplier,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                reorder_level=reorder_level,
                image=image
            )

            messages.success(request, f"Product '{name}' has been added successfully!")
            return redirect('products_list')

        except Exception as e:
            messages.error(request, f"Failed to add product. Error: {e}")
            return redirect('product_add')

    else:
        # On a GET request, provide categories and suppliers for the form
        categories = Category.objects.all()
        suppliers = Supplier.objects.all()
        context = {
            'categories': categories,
            'suppliers': suppliers
        }
        return render(request, 'inventory/product_add.html', context)


def product_edit_view(request, product_id):
    product = Product.objects.get(id=product_id)
    categories = Category.objects.all()
    suppliers = Supplier.objects.all()

    if request.method == 'POST':
        try:
            product.name = request.POST.get('name')
            product.sku = request.POST.get('sku')
            product.description = request.POST.get('description')
            product.quantity = request.POST.get('quantity', 0)
            product.unit_price = request.POST.get('unit_price')
            product.reorder_level = request.POST.get('reorder_level', 10)

            category_id = request.POST.get('category')
            supplier_id = request.POST.get('supplier')

            product.category = Category.objects.get(id=category_id)
            product.supplier = Supplier.objects.get(id=supplier_id) if supplier_id else None

            if request.FILES.get('image'):
                product.image = request.FILES.get('image')

            product.save()
            messages.success(request, f"Product '{product.name}' updated successfully!")
            return redirect('products_list')

        except Exception as e:
            messages.error(request, f"Failed to update product. Error: {e}")

    context = {
        'product': product,
        'categories': categories,
        'suppliers': suppliers,
    }
    return render(request, 'inventory/product_edit.html', context)

def product_delete_view(request, product_id):
    product = Product.objects.get(id=product_id)
    if request.method == 'POST':
        try:
            product.delete()
            messages.success(request, f"Product '{product.name}' has been deleted.")
        except ProtectedError:
            messages.error(request, f"Cannot delete '{product.name}' because it has sales records. You can set its stock to 0 instead.")
        return redirect('products_list')
    return redirect('products_list')

def categories_list_view(request):
    categories = Category.objects.all()

    total_categories = categories.count()

    context = {
        'categories': categories,
        'total_categories': total_categories
    }

    return render(request, 'inventory/categories_list.html', context)

def category_add_view(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            description = request.POST.get('description')
            
            if not name:
                messages.error(request, "Category name is required.")
                return redirect('category_add')
                
            Category.objects.create(name=name, description=description)
            messages.success(request, f"Category '{name}' added successfully!")
            return redirect('categories_list')
        except Exception as e:
            messages.error(request, f"Failed to add category. Error: {e}")
            
    return render(request, 'inventory/category_add.html')

def category_detail_view(request, category_id):
    category = Category.objects.get(id=category_id)
    products = category.products.all()
    
    # Stats
    total_products = products.count()
    total_stock = products.aggregate(Sum('quantity'))['quantity__sum'] or 0
    total_value = sum(p.total_value for p in products)
    low_stock_count = products.filter(quantity__lte=F('reorder_level')).count()
    
    context = {
        'category': category,
        'products': products,
        'total_products': total_products,
        'total_stock': total_stock,
        'total_value': total_value,
        'low_stock_count': low_stock_count,
    }
    return render(request, 'inventory/category_detail.html', context)

def category_edit_view(request, category_id):
    category = Category.objects.get(id=category_id)
    
    if request.method == 'POST':
        try:
            category.name = request.POST.get('name')
            category.description = request.POST.get('description')
            category.save()
            messages.success(request, f"Category '{category.name}' updated successfully!")
            return redirect('categories_list')
        except Exception as e:
            messages.error(request, f"Failed to update category. Error: {e}")

    context = {
        'category': category,
        'category_id': category_id
    }
    return render(request, 'inventory/category_edit.html', context)

def category_delete_view(request, category_id):
    category = Category.objects.get(id=category_id)
    if category.products.count() > 0:
        messages.error(request, f"Cannot delete '{category.name}' because it has products.")
        return redirect('categories_list')
        
    category.delete()
    messages.success(request, f"Category '{category.name}' deleted successfully.")
    return redirect('categories_list')

def sales_list_view(request):
    sales = Sale.objects.all().order_by('-sale_date')
    
    search_query = request.GET.get('search', '')
    date_filter = request.GET.get('date', '')

    if search_query:
        sales = sales.filter(
            Q(sale_number__icontains=search_query) |
            Q(customer__name__icontains=search_query) |
            Q(customer_name__icontains=search_query) |
            Q(items__product__name__icontains=search_query) |
            Q(sold_by__username__icontains=search_query)
        ).distinct()

    if date_filter:
        sales = sales.filter(sale_date__date=date_filter)
    
    # Calculate stats
    total_sales = sales.count()
    total_revenue = sales.aggregate(total_revenue=Sum('total_amount'))['total_revenue'] or 0
    
    today = timezone.now().date()
    today_sales_list = Sale.objects.filter(sale_date__date=today)
    today_sales = today_sales_list.count()
    today_revenue = today_sales_list.aggregate(total_revenue=Sum('total_amount'))['total_revenue'] or 0
    
    context = {
        'sales': sales,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'today_sales': today_sales,
        'today_revenue': today_revenue,
        'search_query': search_query,
        'date_filter': date_filter,
    }
    return render(request, 'inventory/sales_list.html', context)

def sale_create_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            customer_id = data.get('customer_id')
            cart = data.get('cart', [])
            payment_method = data.get('payment_method', 'CASH')
            amount_paid = data.get('amount_paid')

            if not cart or amount_paid is None:
                return JsonResponse({'error': 'Missing required data'}, status=400)

            with transaction.atomic():
                customer = None
                if customer_id:
                    customer = Customer.objects.get(id=customer_id)

                sale = Sale.objects.create(
                    customer=customer,
                    payment_method=payment_method,
                    amount_paid=amount_paid,
                    sold_by=request.user,
                    sale_number=f"SALE-{timezone.now().strftime('%Y%m%d%H%M%S')}"
                )

                total_amount = 0
                for item in cart:
                    product = Product.objects.get(id=item['product_id'])
                    quantity = int(item['quantity'])
                    
                    if product.quantity < quantity:
                        raise Exception(f"Not enough stock for {product.name}")

                    subtotal = product.unit_price * quantity
                    total_amount += subtotal

                    SaleItem.objects.create(
                        sale=sale,
                        product=product,
                        quantity=quantity,
                        unit_price=product.unit_price,
                        subtotal=subtotal
                    )

                sale.total_amount = total_amount
                sale.change_given = Decimal(amount_paid) - total_amount
                sale.save()

            return JsonResponse({'success': True, 'sale_id': sale.id})

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    else:
        return render(request, 'inventory/sale_create.html')

def sale_detail_view(request, sale_id):
    try:
        sale = Sale.objects.get(id=sale_id)
        items = sale.items.all()
        context = {
            'sale': sale,
            'items': items
        }
        return render(request, 'inventory/sale_detail.html', context)
    except Sale.DoesNotExist:
        return redirect('sales_list')

def purchases_list_view(request):
    purchases = Purchase.objects.all().order_by('-purchase_date')
    
    # Filters
    supplier_filter = request.GET.get('supplier')
    status_filter = request.GET.get('status')
    date_filter = request.GET.get('date')
    
    if supplier_filter:
        purchases = purchases.filter(supplier_id=supplier_filter)
    if status_filter:
        purchases = purchases.filter(payment_status=status_filter)
    if date_filter:
        purchases = purchases.filter(purchase_date__date=date_filter)
        
    # Stats
    total_purchases = purchases.count()
    total_amount = purchases.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_paid = purchases.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
    total_balance = total_amount - total_paid
    
    suppliers = Supplier.objects.all()
    
    context = {
        'purchases': purchases,
        'total_purchases': total_purchases,
        'total_amount': total_amount,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'suppliers': suppliers,
        'supplier_filter': supplier_filter,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    return render(request, 'inventory/purchases_list.html', context)

@login_required
def purchase_create_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            supplier_id = data.get('supplier_id')
            items = data.get('items', [])
            amount_paid = Decimal(str(data.get('amount_paid', 0)))
            notes = data.get('notes', '')

            if not supplier_id or not items:
                return JsonResponse({'success': False, 'error': 'Supplier and items are required.'})

            with transaction.atomic():
                supplier = Supplier.objects.get(id=supplier_id)
                
                # Create Purchase object
                purchase = Purchase.objects.create(
                    supplier=supplier,
                    amount_paid=amount_paid,
                    notes=notes,
                    purchased_by=request.user,
                    purchase_number=f"PUR-{timezone.now().strftime('%Y%m%d%H%M%S')}"
                )
                
                total_amount = 0
                for item in items:
                    product = Product.objects.get(id=item['product_id'])
                    quantity = int(item['quantity'])
                    unit_cost = Decimal(str(item['unit_cost']))
                    
                    subtotal = quantity * unit_cost
                    total_amount += subtotal
                    
                    PurchaseItem.objects.create(
                        purchase=purchase,
                        product=product,
                        quantity=quantity,
                        unit_cost=unit_cost,
                        subtotal=subtotal
                    )
                
                # Update purchase totals and status
                purchase.total_amount = total_amount
                if amount_paid >= total_amount:
                    purchase.payment_status = 'PAID'
                elif amount_paid > 0:
                    purchase.payment_status = 'PARTIAL'
                else:
                    purchase.payment_status = 'UNPAID'
                purchase.save()

            return JsonResponse({
                'success': True, 
                'message': 'Purchase completed successfully!',
                'redirect_url': '/purchases/'
            })

        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    # GET request
    products = Product.objects.all()
    suppliers = Supplier.objects.all()
    context = {
        'products': products,
        'suppliers': suppliers,
    }
    return render(request, 'inventory/purchase_create.html', context)

def purchase_detail_view(request, purchase_id):
    purchase = Purchase.objects.get(id=purchase_id)
    items = purchase.items.all()
    context = {
        'purchase': purchase,
        'items': items,
    }
    return render(request, 'inventory/purchase_detail.html', context)

def stock_movements_view(request):
    movements = StockMovement.objects.all().order_by('-date_created')
    
    # Filters
    product_filter = request.GET.get('product')
    type_filter = request.GET.get('type')
    date_filter = request.GET.get('date')
    
    if product_filter:
        movements = movements.filter(product_id=product_filter)
    if type_filter:
        movements = movements.filter(movement_type=type_filter)
    if date_filter:
        movements = movements.filter(date_created__date=date_filter)
        
    # Stats
    total_movements = movements.count()
    stock_in = movements.filter(movement_type__in=['IN', 'RETURN']).aggregate(Sum('quantity'))['quantity__sum'] or 0
    stock_out = movements.filter(movement_type__in=['OUT', 'DAMAGE', 'ADJUSTMENT']).aggregate(Sum('quantity'))['quantity__sum'] or 0
    
    products = Product.objects.all()
    
    context = {
        'movements': movements,
        'total_movements': total_movements,
        'stock_in': stock_in,
        'stock_out': stock_out,
        'products': products,
        'product_filter': product_filter,
        'type_filter': type_filter,
        'date_filter': date_filter,
    }
    return render(request, 'inventory/stock_movements.html', context)

def product_search_api(request):
    query = request.GET.get('q', '')
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query)
        )
    else:
        products = Product.objects.none()

    results = []
    for product in products:
        results.append({
            'id': product.id,
            'name': product.name,
            'sku': product.sku,
            'unit_price': product.unit_price,
            'quantity': product.quantity,
        })

    return JsonResponse({'products': results})

from django.db.models import Sum, Count, F

def analytics_view(request):
    # Summary Data
    total_revenue = Sale.objects.aggregate(total=Sum('total_amount'))['total'] or 0
    total_sales = Sale.objects.count()
    
    # Top Product
    top_product_data = SaleItem.objects.values('product__name').annotate(
        total_qty=Sum('quantity')
    ).order_by('-total_qty').first()
    top_product = top_product_data['product__name'] if top_product_data else "No Sales Yet"
    
    # Low Stock Items
    low_stock = Product.objects.filter(quantity__lte=F('reorder_level')).count()
    
    # Category Data for Chart
    category_sales = Category.objects.annotate(
        sales_count=Count('products__saleitem')
    ).values('name', 'sales_count')
    
    category_labels = [c['name'] for c in category_sales]
    category_data = [c['sales_count'] for c in category_sales]
    
    # Last 30 days revenue for Chart
    thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
    daily_revenue = Sale.objects.filter(sale_date__gte=thirty_days_ago).extra(
        select={'day': "date(sale_date)"}
    ).values('day').annotate(total=Sum('total_amount')).order_by('day')
    
    revenue_labels = [str(d['day']) for d in daily_revenue]
    revenue_data = [float(d['total']) for d in daily_revenue]
    
    context = {
        'total_revenue': total_revenue,
        'total_sales': total_sales,
        'top_product': top_product,
        'low_stock': low_stock,
        'category_labels': json.dumps(category_labels),
        'category_data': json.dumps(category_data),
        'revenue_labels': json.dumps(revenue_labels),
        'revenue_data': json.dumps(revenue_data),
    }
    return render(request, 'inventory/analytics.html', context)

def customers_list_view(request):
    customers = Customer.objects.all().order_by('-date_registered')
    context = {
        'customers': customers
    }
    return render(request, 'inventory/customers_list.html', context)

def customer_add_view(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            email = request.POST.get('email')
            address = request.POST.get('address')

            if not name or not phone:
                messages.error(request, "Name and Phone are required.")
                return render(request, 'inventory/customer_add.html')

            if Customer.objects.filter(phone=phone).exists():
                messages.error(request, f"A customer with phone {phone} already exists.")
                return render(request, 'inventory/customer_add.html')

            Customer.objects.create(
                name=name,
                phone=phone,
                email=email,
                address=address
            )
            messages.success(request, f"Customer '{name}' added successfully!")
            return redirect('customers_list')
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return render(request, 'inventory/customer_add.html')

def customer_edit_view(request, customer_id):
    customer = Customer.objects.get(id=customer_id)
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            email = request.POST.get('email')
            address = request.POST.get('address')

            if not name or not phone:
                messages.error(request, "Name and Phone are required.")
                return render(request, 'inventory/customer_edit.html', {'customer': customer})

            # Check if phone is being changed to one that already exists
            if customer.phone != phone and Customer.objects.filter(phone=phone).exists():
                messages.error(request, f"A customer with phone {phone} already exists.")
                return render(request, 'inventory/customer_edit.html', {'customer': customer})

            customer.name = name
            customer.phone = phone
            customer.email = email
            customer.address = address
            customer.save()

            messages.success(request, f"Customer '{name}' updated successfully!")
            return redirect('customers_list')
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return render(request, 'inventory/customer_edit.html', {'customer': customer})
@login_required
def settings_view(request):
    settings, created = StoreSetting.objects.get_or_create(id=1)
    users = User.objects.all().order_by('date_joined')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_store':
            settings.store_name = request.POST.get('store_name')
            settings.address = request.POST.get('address')
            settings.phone = request.POST.get('phone')
            settings.email = request.POST.get('email')
            settings.save()
            messages.success(request, 'Store settings updated successfully!')
            
        elif action == 'delete_user':
            user_id = request.POST.get('user_id')
            if str(request.user.id) == str(user_id):
                messages.error(request, "You cannot delete yourself!")
            else:
                try:
                    user_to_delete = User.objects.get(id=user_id)
                    username = user_to_delete.username
                    user_to_delete.delete()
                    messages.success(request, f"User {username} deleted successfully.")
                except User.DoesNotExist:
                    messages.error(request, "User not found.")
                    
        elif action == 'toggle_staff':
            user_id = request.POST.get('user_id')
            try:
                user_to_toggle = User.objects.get(id=user_id)
                user_to_toggle.is_staff = not user_to_toggle.is_staff
                user_to_toggle.save()
                status = "Staff" if user_to_toggle.is_staff else "Regular User"
                messages.success(request, f"User {user_to_toggle.username} is now a {status}.")
            except User.DoesNotExist:
                messages.error(request, "User not found.")
                
        return redirect('settings')
        
    return render(request, 'inventory/settings.html', {
        'settings': settings,
        'users': users
    })


def user_edit_view(request, user_id):
    user_to_edit = User.objects.get(id=user_id)
    
    if request.method == 'POST':
        user_to_edit.first_name = request.POST.get('first_name')
        user_to_edit.last_name = request.POST.get('last_name')
        user_to_edit.email = request.POST.get('email')
        user_to_edit.save()
        messages.success(request, f"User {user_to_edit.username} updated successfully.")
        return redirect('settings')
        
    return render(request, 'inventory/user_edit.html', {'user_to_edit': user_to_edit})

def new_sale_view(request):
    products = Product.objects.all()  # fetch all products
    customers = Customer.objects.all()  # for dropdown
    context = {
        'products': products,
        'customers': customers
    }
    return render(request, 'sales/new_sale.html', context)

@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password was successfully updated!")
            return redirect("dashboard")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "registration/change_password.html", {"form": form})

