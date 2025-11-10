from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import Profile, FoodItem, Order, OrderItem, Payment


# ==============================
# INLINE: ORDER ITEMS
# ==============================
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('food_item', 'quantity', 'price', 'get_total')
    can_delete = False

    def get_total(self, obj):
        return f"NPR {obj.get_total()}"
    get_total.short_description = "Subtotal"


# ==============================
# PROFILE ADMIN
# ==============================
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_full_name', 'get_user_type', 'phone', 'address', 'user_active']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone']
    list_filter = ['user__is_staff', 'user__is_superuser', 'user__is_active']
    readonly_fields = ['user']
    
    # Make phone editable in list view
    list_editable = ['phone']

    fieldsets = (
        ("User Information", {'fields': ('user',)}),
        ("Contact Details", {'fields': ('phone', 'address')}),
    )

    def get_full_name(self, obj):
        full_name = f"{obj.user.first_name} {obj.user.last_name}".strip()
        return full_name if full_name else obj.user.username
    get_full_name.short_description = 'Full Name'

    def get_user_type(self, obj):
        if obj.user.is_superuser:
            return format_html('<span style="color: red; font-weight: bold;">⚠️ SUPERUSER</span>')
        elif obj.user.is_staff:
            return format_html('<span style="color: orange; font-weight: bold;">⚠️ STAFF</span>')
        return format_html('<span style="color: green; font-weight: bold;">✅ CUSTOMER</span>')
    get_user_type.short_description = 'User Type'

    def user_active(self, obj):
        return obj.user.is_active
    user_active.boolean = True
    user_active.short_description = 'Active'


# ==============================
# FOOD ITEM ADMIN
# ==============================
@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['is_active']
    readonly_fields = ['created_at']

    fieldsets = (
        ("Food Details", {'fields': ('name', 'description', 'price', 'image')}),
        ("Status", {'fields': ('is_active', 'created_at')}),
    )


# ==============================
# ORDER ADMIN (WITH MAP)
# ==============================
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_id', 'user', 'get_user_type',
        'has_gps_location', 'total_amount',
        'status', 'payment_method', 'created_at'
    ]
    list_filter = [
        'status', 'payment_method', 'created_at',
        'user__is_staff', 'user__is_superuser'
    ]
    search_fields = ['order_id', 'user__username', 'user__first_name', 'user__last_name', 'phone']
    readonly_fields = ['order_id', 'created_at', 'updated_at', 'view_map']
    inlines = [OrderItemInline]

    fieldsets = (
        ("⚠️ User Information", {'fields': ('order_id', 'user', 'phone')}),
        ("🏠 Address Information", {'fields': ('delivery_address', 'full_address', 'landmark')}),
        ("📍 GPS Location", {'fields': ('latitude', 'longitude', 'address_type', 'view_map'), 'classes': ('collapse',)}),
        ("📦 Order Details", {'fields': ('total_amount', 'status', 'payment_method')}),
        ("🕐 Timestamps", {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def get_user_type(self, obj):
        if obj.user.is_superuser:
            return format_html('<span style="background: #dc3545; color: white; padding: 3px 8px; border-radius: 3px;">⚠️ ADMIN ORDER</span>')
        elif obj.user.is_staff:
            return format_html('<span style="background: #ffc107; color: black; padding: 3px 8px; border-radius: 3px;">⚠️ STAFF ORDER</span>')
        return format_html('<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 3px;">✅ CUSTOMER</span>')
    get_user_type.short_description = 'User Type'

    def has_gps_location(self, obj):
        if obj.latitude and obj.longitude:
            return format_html('<span style="color: green; font-weight: bold;">✅ Map</span>')
        return format_html('<span style="color: gray;">❌ Manual</span>')
    has_gps_location.short_description = 'Location'

    def view_map(self, obj):
        if obj.latitude and obj.longitude:
            html = f"""
            <div style="margin-top:10px;">
                <h4>📍 Delivery Location</h4>
                <div id="map-{obj.id}" style="height:400px; border-radius:8px; border:1px solid #ccc;"></div>
                <p><strong>Coordinates:</strong> {obj.latitude}, {obj.longitude}</p>
                <p><a href="https://www.google.com/maps?q={obj.latitude},{obj.longitude}" target="_blank">Open in Google Maps</a></p>
            </div>
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <script>
                setTimeout(function() {{
                    var map = L.map('map-{obj.id}').setView([{obj.latitude}, {obj.longitude}], 15);
                    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                        maxZoom: 19,
                        attribution: '© OpenStreetMap contributors'
                    }}).addTo(map);
                    var marker = L.marker([{obj.latitude}, {obj.longitude}]).addTo(map);
                    marker.bindPopup("Order: {obj.order_id}").openPopup();
                }}, 400);
            </script>
            """
            return mark_safe(html)
        return mark_safe("<p style='color: gray;'>No GPS coordinates available.</p>")
    view_map.short_description = "Location Map"


# ==============================
# PAYMENT ADMIN
# ==============================
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'order', 'get_user', 'amount',
        'payment_method', 'status', 'transaction_id', 'created_at'
    ]
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order__order_id', 'transaction_id', 'order__user__username']
    readonly_fields = ['created_at']

    fieldsets = (
        ("Payment Details", {'fields': ('order', 'payment_method', 'amount', 'status')}),
        ("Transaction Information", {'fields': ('transaction_id', 'created_at')}),
    )

    def get_user(self, obj):
        return obj.order.user.username
    get_user.short_description = 'Customer'


# ==============================
# ADMIN SITE CUSTOMIZATION
# ==============================
admin.site.site_header = "QuickBites Admin Panel"
admin.site.site_title = "QuickBites Admin"
admin.site.index_title = "Welcome to QuickBites Administration"