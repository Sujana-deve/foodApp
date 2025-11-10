from django.shortcuts import redirect
from django.contrib import messages
from django.urls import resolve

class BlockAdminFromCustomerSiteMiddleware:
    """
    Middleware to prevent admin/staff users from accessing customer-facing pages.
    Admins should only use the Django admin panel.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Get current URL name
        current_url = resolve(request.path_info).url_name
        
        # URLs that admins are allowed to access
        allowed_urls = [
            'admin:index',  # Admin panel
            'admin:login',  # Admin login
            'admin:logout', # Admin logout
            'logout',       # Customer logout (to allow admin to logout)
        ]
        
        # Check if user is authenticated and is admin/staff
        if request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                # Check if trying to access customer pages
                if current_url not in allowed_urls and not request.path.startswith('/admin/'):
                    messages.warning(
                        request, 
                        'Admin users cannot access the customer site. Please use the admin panel.'
                    )
                    return redirect('/admin/')
        
        response = self.get_response(request)
        return response