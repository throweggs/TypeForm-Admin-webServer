import json

from django.http import HttpResponse
from django.shortcuts import render


# Create your views here.
def endpoints(request):
    if request.method == "GET":
        context = {
            "title": "Endpoints",
            "message": "Welcome to the Endpoints page.",
        }
        return render(
            request,
            "endpoints/home_page.html",
            context=context,
            status=200,
        )
