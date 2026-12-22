from django.shortcuts import render

# Create your views here.
from django.shortcuts import render

# Create your views here.

from django.http import HttpResponse
def blog(request):
    # features = FarmhouseFeature.objects.filter(is_active=True)
    return HttpResponse("blog")




from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q, F
from django.utils.html import strip_tags

from .models import Blog, PageSEO


# =====================================
# BLOG LIST VIEW
# =====================================

def blog_list(request):
    blogs = Blog.objects.filter(
        is_active=True
    ).order_by("slot_position", "-created_at")

    # Search blogs by title, description, or keywords
    search_query = request.GET.get("q", "").strip()

    if search_query:
        blogs = blogs.filter(
            Q(title__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(meta_keywords__icontains=search_query)
        )

    # Featured blogs
    featured_blogs = Blog.objects.filter(
        is_active=True,
        featured=True
    ).order_by("slot_position", "-created_at")[:3]

    # Pagination
    paginator = Paginator(blogs, 9)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # SEO settings
    page_seo = PageSEO.objects.filter(
        page="blog"
    ).first()

    context = {
        "blogs": page_obj,
        "page_obj": page_obj,
        "featured_blogs": featured_blogs,
        "search_query": search_query,
        "page_seo": page_seo,
        "meta_title": (
            page_seo.meta_title
            if page_seo and page_seo.meta_title
            else "Our Blog"
        ),
        "meta_description": (
            page_seo.meta_description
            if page_seo and page_seo.meta_description
            else "Read our latest blogs, travel guides, and updates."
        ),
        "meta_keywords": (
            page_seo.meta_keywords
            if page_seo and page_seo.meta_keywords
            else ""
        ),
    }

    return render(request, "blog_list.html", context)


# =====================================
# BLOG DETAIL VIEW
# =====================================

def blog_detail(request, slug):
    blog = get_object_or_404(
        Blog,
        slug=slug,
        is_active=True
    )

    # Increment view count directly in the database
    Blog.objects.filter(pk=blog.pk).update(
        views=F("views") + 1
    )

    # Keep the updated count in the current object
    blog.refresh_from_db(fields=["views"])

    # Related blogs
    related_blogs = Blog.objects.filter(
        is_active=True
    ).exclude(
        pk=blog.pk
    ).order_by("-created_at")[:3]

    # Use blog-specific SEO metadata when available
    meta_title = (
        blog.meta_title
        or blog.title
    )

    meta_description = (
        blog.meta_description
        or blog.short_description
    )

    meta_keywords = blog.meta_keywords or ""

    context = {
        "blog": blog,
        "related_blogs": related_blogs,
        "meta_title": meta_title,
        "meta_description": meta_description,
        "meta_keywords": meta_keywords,
    }

    return render(request, "blog_detail.html", context)
