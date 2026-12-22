from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse
# from farmhouse.models import FarmhouseFeature


def farmhouse_features_view(request):
    # features = FarmhouseFeature.objects.filter(is_active=True)
    return HttpResponse("something else")