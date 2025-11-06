from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods
from .models import CustomerProfile

@login_required
@require_http_methods(["GET"])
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


@login_required
@require_http_methods(["GET"])
def search_customers(request):
    """Search customers by press name (returns multiple results)"""
    query = request.GET.get('q', '').strip()
    
    if not query:
        return JsonResponse({'success': False, 'message': 'No search query provided'})
    
    # Search for customers by press name (partial match)
    customers = CustomerProfile.objects.filter(press_name__icontains=query)[:10]  # Limit to 10 results
    
    if customers:
        customer_list = []
        for customer in customers:
            customer_list.append({
                'customer_id': customer.customer_id,
                'press_name': customer.press_name or '',
                'whatsapp_number': customer.whatsapp_number or '',
                'customer_type': customer.customer_type or '',
            })
        
        return JsonResponse({
            'success': True,
            'customers': customer_list
        })
    else:
        return JsonResponse({
            'success': False,
            'message': f'No customers found for "{query}"'
        })


@login_required
@require_http_methods(["GET"])
def get_customer_by_id(request):
    """Get customer by ID and return press name - specifically for job entry form"""
    customer_id = request.GET.get('customer_id', '').strip()
    
    if not customer_id:
        return JsonResponse({'success': False, 'message': 'Customer ID is required'})
    
    # Format numeric ID to CUST001 format (3-digit padding to match existing format)
    if customer_id.isdigit():
        formatted_customer_id = f"CUST{int(customer_id):03d}"
    else:
        formatted_customer_id = customer_id
    
    try:
        customer = CustomerProfile.objects.get(customer_id=formatted_customer_id)
        return JsonResponse({
            'success': True,
            'customer_id': customer.customer_id,
            'press_name': customer.press_name or '',
        })
    except CustomerProfile.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Customer not found'
        })