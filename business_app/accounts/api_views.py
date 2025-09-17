from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import CustomerProfile

@login_required
def search_customer(request):
    """Search customer by ID number or press name"""
    query = request.GET.get('q', '').strip()
    
    if not query:
        return JsonResponse({'success': False, 'message': 'No search query provided'})
    
    customer = None
    
    # Try to find by numeric ID (e.g., "1" -> "CUST001")
    if query.isdigit():
        customer_id = f"CUST{int(query):03d}"
        try:
            customer = CustomerProfile.objects.get(customer_id=customer_id)
        except CustomerProfile.DoesNotExist:
            pass
    
    # If not found by ID, try to find by press name
    if not customer:
        try:
            customer = CustomerProfile.objects.get(press_name__icontains=query)
        except CustomerProfile.DoesNotExist:
            pass
        except CustomerProfile.MultipleObjectsReturned:
            # If multiple matches, get the first one
            customer = CustomerProfile.objects.filter(press_name__icontains=query).first()
    
    if customer:
        return JsonResponse({
            'success': True,
            'customer': {
                'customer_id': customer.customer_id,
                'press_name': customer.press_name or '',
                'whatsapp_number': customer.whatsapp_number or '',
                'customer_type': customer.customer_type or '',
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'message': f'Customer not found for "{query}"'
        })