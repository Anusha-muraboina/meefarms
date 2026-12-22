from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse


# def home(request):
#     return HttpResponse("Welcome to our website")

from .models import Feature

from contact.models import Contact

from django.shortcuts import render


# def home(request):
#     return render(request, "home.html")


def login_view(request):
    return render(request, "login.html")


def register_view(request):
    return render(request, "register.html")


def forgot_password(request):
    return render(request, "forgot_password.html")


# from django.shortcuts import render


# def project_detail(request):
#     return render(
#         request,
        
#         "detail.html"
#     )
    
    
    
    
# def terms(request):
#     return render(
#         request,
#         "pages/terms.html"
#     )
    
    
# def privacy_policy(request):
#     return render(
#         request,
#         "pages/privacy_policy.html"
#     )
    
from rating.models import Rating
   
   
from django.shortcuts import render, get_object_or_404
from django.db.models import Prefetch

from .models import (
    Farmhouse,
    FarmImage,
    Amenity,
    Offer,
    FAQ,
    PropertyRule,
    HealthySafety,
    CancellationPolicy,
    HeroSlides,
    
)

from blog.models import PageSEO
# ============================================================
# HOME PAGE
# ============================================================

def home(request):

    farmhouses = (
        Farmhouse.objects
        .filter(is_active=True)
        .select_related("pricing")
        .prefetch_related(

            # ------------------------------------------------
            # Gallery Images
            # ------------------------------------------------
            Prefetch(
                "images",
                queryset=FarmImage.objects.filter(
                    is_active=True
                ).order_by("order"),
                to_attr="active_images",
            ),

            # ------------------------------------------------
            # Amenities
            # ------------------------------------------------
            Prefetch(
                "amenities",
                queryset=Amenity.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_amenities",
            ),

            # ------------------------------------------------
            # Property Rules
            # ------------------------------------------------
            Prefetch(
                "property_rules",
                queryset=PropertyRule.objects.filter(
                    is_active=True
                ).order_by("order", "title"),
                to_attr="active_rules",
            ),

            # ------------------------------------------------
            # Things To Carry
            # ------------------------------------------------
            Prefetch(
                "healthysafety",
                queryset=HealthySafety.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_things_to_carry",
            ),

            # ------------------------------------------------
            # Cancellation Policies
            # ------------------------------------------------
            Prefetch(
                "cancellation_policy",
                queryset=CancellationPolicy.objects.filter(
                    is_active=True
                ),
                to_attr="active_cancellation_policies",
            ),
        )
    )

   

   # ========== REVIEWS FOR HOMEPAGE SLIDER ==========
    ratings = (
        Rating.objects
        .filter(active=True)
        .select_related("user", "farmhouse")
        .prefetch_related("images")
        .order_by("-created_at")[:15]          # latest 15 reviews
    )
    
        # Active venue highlights
    features = Feature.objects.filter(
        is_active=True
    ).order_by("order", "id")
    
    
    hero_slides = HeroSlides.objects.filter(
        is_active=True
    ).order_by("order", "-created_at")
    
    page_seo = PageSEO.objects.filter(page="home").first()

    
        # Contact form submission
    if request.method == "POST" and request.POST.get("form_type") == "contact":
        contact = Contact.objects.create(
            first_name=request.POST.get("first_name", "").strip(),
            last_name=request.POST.get("last_name", "").strip(),
            email=request.POST.get("email", "").strip(),
            phone=request.POST.get("phone", "").strip(),
            farmhouse_id=request.POST.get("farmhouse") or None,
            message=request.POST.get("message", "").strip(),
        )

        from django.contrib import messages
        messages.success(
            request,
            "Thank you! Your enquiry has been submitted successfully."
        )

        from django.shortcuts import redirect
        return redirect("home")
    
    
    context = {
        "farmhouses": farmhouses,
        "ratings": ratings,
        "features": features,
        "hero_slides": hero_slides,
        "page_seo": page_seo,
    }

    return render(
        request,
        "home.html",
        context
    )


# ============================================================
# LOGIN
# ============================================================

def login_view(request):
    return render(
        request,
        "login.html"
    )


# ============================================================
# REGISTER
# ============================================================

def register_view(request):
    return render(
        request,
        "register.html"
    )


# ============================================================
# FORGOT PASSWORD
# ============================================================

def forgot_password(request):
    return render(
        request,
        "forgot_password.html"
    )


# ============================================================
# FARMHOUSE LIST PAGE
# ============================================================

def farmhouse_list(request):

    farmhouses = (
        Farmhouse.objects
        .filter(is_active=True)
        .select_related("pricing")
        .prefetch_related(

            # ------------------------------------------------
            # Gallery Images
            # ------------------------------------------------
            Prefetch(
                "images",
                queryset=FarmImage.objects.filter(
                    is_active=True
                ).order_by("order"),
                to_attr="active_images",
            ),

            # ------------------------------------------------
            # Amenities
            # ------------------------------------------------
            Prefetch(
                "amenities",
                queryset=Amenity.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_amenities",
            ),

            # ------------------------------------------------
            # Property Rules
            # ------------------------------------------------
            Prefetch(
                "property_rules",
                queryset=PropertyRule.objects.filter(
                    is_active=True
                ).order_by("order", "title"),
                to_attr="active_rules",
            ),

            # ------------------------------------------------
            # Things To Carry
            # ------------------------------------------------
            Prefetch(
                "healthysafety",
                queryset=HealthySafety.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_things_to_carry",
            ),

            # ------------------------------------------------
            # Cancellation Policies
            # ------------------------------------------------
            Prefetch(
                "cancellation_policy",
                queryset=CancellationPolicy.objects.filter(
                    is_active=True
                ),
                to_attr="active_cancellation_policies",
            ),
        )
    )

    context = {
        "farmhouses": farmhouses,
    }

    return render(
        request,
        "farmhouse_list.html",
        context
    )


# ============================================================
# FARMHOUSE DETAIL PAGE
# ============================================================

# def farmhouse_detail(request, slug):

#     farmhouse = get_object_or_404(

#         Farmhouse.objects
#         .filter(is_active=True)

#         # ----------------------------------------------------
#         # One-to-one / ForeignKey relationships
#         # ----------------------------------------------------
#         .select_related(
#             "pricing",
#         )

#         # ----------------------------------------------------
#         # Many-to-many / reverse relationships
#         # ----------------------------------------------------
#         .prefetch_related(

#             # =================================================
#             # ACTIVE GALLERY
#             # =================================================
#             Prefetch(
#                 "images",
#                 queryset=FarmImage.objects.filter(
#                     is_active=True
#                 ).order_by("order"),
#                 to_attr="active_images",
#             ),

#             # =================================================
#             # ACTIVE AMENITIES
#             # =================================================
#             Prefetch(
#                 "amenities",
#                 queryset=Amenity.objects.filter(
#                     is_active=True
#                 ).order_by("order", "name"),
#                 to_attr="active_amenities",
#             ),

#             # =================================================
#             # ACTIVE OFFERS
#             # =================================================
#             Prefetch(
#                 "offers",
#                 queryset=Offer.objects.filter(
#                     is_active=True
#                 ).order_by("start_date"),
#                 to_attr="active_offers",
#             ),

#             # =================================================
#             # ACTIVE PROPERTY RULES
#             # =================================================
#             Prefetch(
#                 "property_rules",
#                 queryset=PropertyRule.objects.filter(
#                     is_active=True
#                 ).order_by("order", "title"),
#                 to_attr="active_rules",
#             ),

#             # =================================================
#             # ACTIVE THINGS TO CARRY
#             # =================================================
#             Prefetch(
#                 "healthysafety",
#                 queryset=HealthySafety.objects.filter(
#                     is_active=True
#                 ).order_by("order", "name"),
#                 to_attr="active_things_to_carry",
#             ),

#             # =================================================
#             # ACTIVE CANCELLATION POLICIES
#             # =================================================
#             Prefetch(
#                 "cancellation_policy",
#                 queryset=CancellationPolicy.objects.filter(
#                     is_active=True
#                 ),
#                 to_attr="active_cancellation_policies",
#             ),
#         ),

#         slug=slug,
#     )


#     # ============================================================
#     # PRICING
#     # ============================================================

#     try:
#         pricing = farmhouse.pricing
#     except Farmhouse.pricing.RelatedObjectDoesNotExist:
#         pricing = None


#     # ============================================================
#     # CANCELLATION POLICY
#     # ============================================================

#     cancellation_policies = getattr(
#         farmhouse,
#         "active_cancellation_policies",
#         []
#     )


#     # ============================================================
#     # CONTEXT
#     # ============================================================

#     context = {

#         # --------------------------------------------------------
#         # Main farmhouse
#         # --------------------------------------------------------
#         "farmhouse": farmhouse,

#         # --------------------------------------------------------
#         # Backward compatibility
#         # --------------------------------------------------------
#         "farm": farmhouse,

#         # --------------------------------------------------------
#         # Main image
#         # --------------------------------------------------------
#         "main_image": farmhouse.image,

#         # --------------------------------------------------------
#         # Gallery
#         # --------------------------------------------------------
#         "gallery": getattr(
#             farmhouse,
#             "active_images",
#             []
#         ),

#         # --------------------------------------------------------
#         # Amenities
#         # --------------------------------------------------------
#         "amenities": getattr(
#             farmhouse,
#             "active_amenities",
#             []
#         ),

#         # --------------------------------------------------------
#         # Pricing
#         # --------------------------------------------------------
#         "pricing": pricing,

#         # --------------------------------------------------------
#         # Offers
#         # --------------------------------------------------------
#         "offers": getattr(
#             farmhouse,
#             "active_offers",
#             []
#         ),

#         # --------------------------------------------------------
#         # Property Rules
#         # --------------------------------------------------------
#         "rules": getattr(
#             farmhouse,
#             "active_rules",
#             []
#         ),

#         # --------------------------------------------------------
#         # Things To Carry
#         # --------------------------------------------------------
#         "things_to_carry": getattr(
#             farmhouse,
#             "active_things_to_carry",
#             []
#         ),

#         # --------------------------------------------------------
#         # Cancellation Policies
#         # --------------------------------------------------------
#         "cancellation_policy": cancellation_policies,

#         # Also expose plural version
#         "cancellation_policies": cancellation_policies,
#     }


#     return render(
#         request,
#         "detail.html",
#         context
#     )

from django.shortcuts import get_object_or_404, render
from django.db.models import Prefetch

from .models import (
    Farmhouse,
    FarmImage,
    Amenity,
    Offer,
    PropertyRule,

    CancellationPolicy,
)

from django.shortcuts import get_object_or_404, render
from django.db.models import Prefetch
from .models import Farmhouse, FarmImage, Amenity, Offer, PropertyRule, HealthySafety, CancellationPolicy

def farmhouse_detail(request, slug):

    farmhouse = get_object_or_404(
        Farmhouse.objects
        .filter(is_active=True)
        .select_related("pricing")
        .prefetch_related(

            # Gallery
            Prefetch(
                "images",
                queryset=FarmImage.objects.filter(
                    is_active=True
                ).order_by("order"),
                to_attr="active_images",
            ),

            # Amenities
            Prefetch(
                "amenities",
                queryset=Amenity.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_amenities",
            ),

            # Offers
            Prefetch(
                "offers",
                queryset=Offer.objects.filter(
                    is_active=True
                ).order_by("start_date"),
                to_attr="active_offers",
            ),

            # Property Rules
            Prefetch(
                "property_rules",
                queryset=PropertyRule.objects.filter(
                    is_active=True
                ).order_by("order", "title"),
                to_attr="active_rules",
            ),

            # Things to Carry (HealthySafety)
            Prefetch(
                "healthysafety",
                queryset=HealthySafety.objects.filter(
                    is_active=True
                ).order_by("order", "name"),
                to_attr="active_things_to_carry",
            ),

            # Cancellation Policies
            Prefetch(
                "cancellation_policy",
                queryset=CancellationPolicy.objects.filter(
                    is_active=True
                ).order_by("title"),
                to_attr="active_cancellation_policies",
            ),
        ),
        slug=slug,
    )

    # Pricing
    try:
        pricing = farmhouse.pricing
    except Farmhouse.pricing.RelatedObjectDoesNotExist:
        pricing = None

    # Cancellation policies
    cancellation_policies = getattr(
        farmhouse,
        "active_cancellation_policies",
        []
    )


    # Global FAQs - common for all farmhouses
    faqs = FAQ.objects.filter(
        is_active=True
    ).order_by(
        "order",
        "question"
    )

    context = {
        "farmhouse": farmhouse,
        
        # Backward compatibility
        "farm": farmhouse,
        
        # Main image
        "main_image": farmhouse.image,
        
        # Gallery
        "gallery": getattr(
            farmhouse,
            "active_images",
            []
        ),
        
        # Amenities
        "amenities": getattr(
            farmhouse,
            "active_amenities",
            []
        ),
        
        # Pricing
        "pricing": pricing,
        
        # Offers
        "offers": getattr(
            farmhouse,
            "active_offers",
            []
        ),
        
        # Property rules
        "rules": getattr(
            farmhouse,
            "active_rules",
            []
        ),
        
        # Things to carry (Fixed to match to_attr)
        "healthysafety": getattr(
            farmhouse,
            "active_things_to_carry",
            []
        ),
        
        # Cancellation
        "cancellation_policy": cancellation_policies,
        "cancellation_policies": cancellation_policies,
        
            # Global FAQs
        "faqs": faqs,
        
        
        "meta_title": (
            farmhouse.meta_title
            or f"{farmhouse.name} in {farmhouse.location or 'Hyderabad'} | HR Farm Stays"
        ),

        "meta_description": (
            farmhouse.meta_description
            or farmhouse.short_description
            or f"Book {farmhouse.name} in {farmhouse.location or 'Hyderabad'} with HR Farm Stays. Enjoy a comfortable farmhouse stay with spacious rooms, amenities, and a perfect setting for your getaway."
        ),

        "meta_keywords": farmhouse.meta_keywords or "",
    }

    return render(
        request,
        "detail.html",
        context
    )
# ============================================================
# TERMS & CONDITIONS
# ============================================================

def terms(request):

    return render(
        request,
        "pages/terms.html"
    )


# ============================================================
# PRIVACY POLICY
# ============================================================

def privacy_policy(request):

    return render(
        request,
        "pages/privacy_policy.html"
    )