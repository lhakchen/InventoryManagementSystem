from django.contrib import admin

from django.contrib import admin
from .models import Category, Supplier, Customer, Product, StockMovement, Sale, SaleItem, Purchase, PurchaseItem, StoreSetting

@admin.register(StoreSetting)
class StoreSettingAdmin(admin.ModelAdmin):
    list_display = ['store_name', 'phone', 'email']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'date_added']
    search_fields = ['name']


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'phone', 'email']
    search_fields = ['name', 'contact_person', 'email']
    list_filter = ['date_added']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'total_purchases', 'date_registered']
    search_fields = ['name', 'phone', 'email']
    list_filter = ['date_registered']
    readonly_fields = ['total_purchases', 'date_registered']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'quantity', 'unit_price', 'is_low_stock', 'date_added']
    list_filter = ['category', 'supplier', 'date_added']
    search_fields = ['name', 'sku', 'description']
    readonly_fields = ['date_added', 'last_updated']
    
    def is_low_stock(self, obj):
        return obj.is_low_stock
    is_low_stock.boolean = True
    is_low_stock.short_description = 'Low Stock?'


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['product', 'movement_type', 'quantity', 'created_by', 'date_created']
    list_filter = ['movement_type', 'date_created']
    search_fields = ['product__name', 'notes']
    readonly_fields = ['date_created']


# Inline for Sale Items
class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 1
    readonly_fields = ['subtotal']
    fields = ['product', 'quantity', 'unit_price', 'subtotal']


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['sale_number', 'customer', 'customer_name', 'total_amount', 'payment_method', 'sold_by', 'sale_date']
    list_filter = ['payment_method', 'sale_date']
    search_fields = ['sale_number', 'customer__name', 'customer_name']
    readonly_fields = ['sale_number', 'total_amount', 'change_given', 'sale_date']
    inlines = [SaleItemInline]
    
    def save_model(self, request, obj, form, change):
        # Auto-generate sale number if new
        if not obj.sale_number:
            from django.utils import timezone
            date_str = timezone.now().strftime('%Y%m%d')
            last_sale = Sale.objects.filter(sale_number__startswith=f'SALE-{date_str}').order_by('-sale_number').first()
            if last_sale:
                last_num = int(last_sale.sale_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            obj.sale_number = f'SALE-{date_str}-{new_num:04d}'
        
        # Set sold_by to current user
        if not obj.sold_by:
            obj.sold_by = request.user
        
        super().save_model(request, obj, form, change)
        obj.calculate_total()


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ['sale', 'product', 'quantity', 'unit_price', 'subtotal']
    list_filter = ['sale__sale_date']
    search_fields = ['product__name', 'sale__sale_number']


# Inline for Purchase Items
class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1
    readonly_fields = ['subtotal']
    fields = ['product', 'quantity', 'unit_cost', 'subtotal']


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['purchase_number', 'supplier', 'total_amount', 'amount_paid', 'balance', 'payment_status', 'purchase_date']
    list_filter = ['payment_status', 'purchase_date', 'supplier']
    search_fields = ['purchase_number', 'supplier__name']
    readonly_fields = ['purchase_number', 'total_amount', 'purchase_date', 'balance']
    inlines = [PurchaseItemInline]
    
    def save_model(self, request, obj, form, change):
        # Auto-generate purchase number if new
        if not obj.purchase_number:
            from django.utils import timezone
            date_str = timezone.now().strftime('%Y%m%d')
            last_purchase = Purchase.objects.filter(purchase_number__startswith=f'PUR-{date_str}').order_by('-purchase_number').first()
            if last_purchase:
                last_num = int(last_purchase.purchase_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            obj.purchase_number = f'PUR-{date_str}-{new_num:04d}'
        
        # Set purchased_by to current user
        if not obj.purchased_by:
            obj.purchased_by = request.user
        
        super().save_model(request, obj, form, change)
        obj.calculate_total()


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ['purchase', 'product', 'quantity', 'unit_cost', 'subtotal']
    list_filter = ['purchase__purchase_date']
    search_fields = ['product__name', 'purchase__purchase_number']
