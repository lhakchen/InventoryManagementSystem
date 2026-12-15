from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),

    # Authentication
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('change-password/', views.change_password, name='change_password'),

    # Products
    path('products/', views.products_list_view, name='products_list'),
    path('products/add/', views.product_add_view, name='product_add'),
    path('products/<int:product_id>/edit/', views.product_edit_view, name='product_edit'),
    path('products/<int:product_id>/delete/', views.product_delete_view, name='product_delete'),

    # Categories
    path('categories/', views.categories_list_view, name='categories_list'),
    path('categories/add/', views.category_add_view, name='category_add'),
    path('categories/<int:category_id>/', views.category_detail_view, name='category_detail'),
    path('categories/<int:category_id>/edit/', views.category_edit_view, name='category_edit'),
    path('categories/<int:category_id>/delete/', views.category_delete_view, name='category_delete'),

    # Customers
    path('customers/', views.customers_list_view, name='customers_list'),
    path('customers/add/', views.customer_add_view, name='customer_add'),
    path('customers/<int:customer_id>/edit/', views.customer_edit_view, name='customer_edit'),

    # Sales
    path('sales/', views.sales_list_view, name='sales_list'),
    path('sales/new/', views.sale_create_view, name='sale_create'),
    path('sales/<int:sale_id>/', views.sale_detail_view, name='sale_detail'),

    # Purchases
    path('purchases/', views.purchases_list_view, name='purchases_list'),
    path('purchases/new/', views.purchase_create_view, name='purchase_create'),
    path('purchases/<int:purchase_id>/', views.purchase_detail_view, name='purchase_detail'),

    # Stock Movements
    path('stock-movements/', views.stock_movements_view, name='stock_movements'),

    # API endpoints
    path('api/products/search/', views.product_search_api, name='product_search_api'),
    
    # Analytics
    path('analytics/', views.analytics_view, name='analytics'),

    # Settings
    path('settings/', views.settings_view, name='settings'),
    path('settings/user/<int:user_id>/edit/', views.user_edit_view, name='user_edit'),
]




