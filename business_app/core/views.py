from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def theme_example(request):
    """
    Example view to demonstrate the gradient theme system
    """
    return render(request, 'theme_example.html')