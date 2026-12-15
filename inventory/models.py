from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, null=True)
    date_added = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Customer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    total_purchases = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date_registered = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date_registered']
        verbose_name_plural = "Customers"
    
    def __str__(self):
        return f"{self.name} - {self.phone}"
    
    @property
    def purchase_count(self):
        """Count total purchases from sales"""
        return self.sales.count()
    
    @property
    def last_purchase_date(self):
        """Get last purchase date"""
        last_sale = self.sales.order_by('-sale_date').first()
        return last_sale.sale_date if last_sale else None


class Product(models.Model):
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=100, unique=True, help_text="Stock Keeping Unit - Unique product code")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    description = models.TextField(blank=True, null=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    quantity = models.IntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    reorder_level = models.IntegerField(default=10, help_text="Minimum quantity before reorder alert")
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    date_added = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_added']
        verbose_name_plural = "Products"
    
    def __str__(self):
        return self.name
    
    @property
    def is_low_stock(self):
        """Check if product stock is at or below reorder level"""
        return self.quantity <= self.reorder_level
    
    @property
    def total_value(self):
        """Calculate total inventory value for this product"""
        return self.quantity * self.unit_price


class StockMovement(models.Model):
    MOVEMENT_TYPES = [
        ('IN', 'Stock In'),
        ('OUT', 'Stock Out'),
        ('RETURN', 'Return'),
        ('DAMAGE', 'Damage'),
        ('ADJUSTMENT', 'Adjustment'),
    ]
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)
    quantity = models.IntegerField()
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date_created']
        verbose_name_plural = "Stock Movements"
    
    def __str__(self):
        return f"{self.product.name} - {self.movement_type} ({self.quantity})"


class Sale(models.Model):
    PAYMENT_METHODS = [
        ('CASH', 'Cash'),
        ('CARD', 'Card'),
        ('MOBILE', 'Mobile Payment'),
        ('CREDIT', 'Credit'),
    ]
    
    sale_number = models.CharField(max_length=100, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    customer_name = models.CharField(max_length=200, blank=True, null=True, help_text="For walk-in customers")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='CASH')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    change_given = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.TextField(blank=True, null=True)
    sold_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sales')
    sale_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-sale_date']
        verbose_name_plural = "Sales"
    
    def __str__(self):
        return f"{self.sale_number} - Rs.{self.total_amount}"
    
    def calculate_total(self):
        """Calculate total from all sale items"""
        total = sum(item.subtotal for item in self.items.all())
        self.total_amount = total
        self.change_given = self.amount_paid - total
        self.save()
        return total


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        verbose_name_plural = "Sale Items"
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    def save(self, *args, **kwargs):
        """Auto-calculate subtotal and deduct stock"""
        # Calculate subtotal
        self.subtotal = self.quantity * self.unit_price
        
        # Only deduct stock on first save (creation)
        if not self.pk:
            # Deduct stock from product
            self.product.quantity -= self.quantity
            self.product.save()
            
            # Create stock movement record
            StockMovement.objects.create(
                product=self.product,
                movement_type='OUT',
                quantity=self.quantity,
                notes=f"Sold via {self.sale.sale_number}",
                created_by=self.sale.sold_by
            )
        
        super().save(*args, **kwargs)


class Purchase(models.Model):
    PAYMENT_STATUS = [
        ('PAID', 'Paid'),
        ('PARTIAL', 'Partially Paid'),
        ('UNPAID', 'Unpaid'),
    ]
    
    purchase_number = models.CharField(max_length=100, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchases')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='UNPAID')
    notes = models.TextField(blank=True, null=True)
    purchased_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    purchase_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-purchase_date']
        verbose_name_plural = "Purchases"
    
    def __str__(self):
        return f"{self.purchase_number} - {self.supplier.name}"
    
    @property
    def balance(self):
        """Calculate remaining balance"""
        return self.total_amount - self.amount_paid
    
    def calculate_total(self):
        """Calculate total from all purchase items"""
        total = sum(item.subtotal for item in self.items.all())
        self.total_amount = total
        
        # Update payment status
        if self.amount_paid >= total:
            self.payment_status = 'PAID'
        elif self.amount_paid > 0:
            self.payment_status = 'PARTIAL'
        else:
            self.payment_status = 'UNPAID'
        
        self.save()
        return total

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    quantity = models.IntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        verbose_name_plural = "Purchase Items"
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_cost
        
        if not self.pk:
            self.product.quantity += self.quantity
            self.product.save()
            
            StockMovement.objects.create(
                product=self.product,
                movement_type='IN',
                quantity=self.quantity,
                notes=f"Purchase {self.purchase.purchase_number}",
                created_by=self.purchase.purchased_by
            )
        
        super().save(*args, **kwargs)


class StoreSetting(models.Model):
    store_name = models.CharField(max_length=200, default='My Store')
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    def __str__(self):
        return self.store_name
