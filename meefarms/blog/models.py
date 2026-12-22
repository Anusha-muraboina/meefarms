from django.db import models

# Create your models here.
from django.db import models

# Create your models here.



from django.db import models

# Create your models here.




from django.db import models
from django.utils.text import slugify
from ckeditor.fields import RichTextField
from ckeditor_uploader.fields import RichTextUploadingField


# =====================================
# BLOG
# =====================================

class Blog(models.Model):

    title = models.CharField(
        max_length=250
    )

    slug = models.SlugField(
        unique=True,
        blank=True
    )
    

    short_description = models.TextField(
        help_text="Short summary"
        
    )

    description = RichTextUploadingField()

    image = models.ImageField(
        upload_to="blogs/"
    )

    author = models.CharField(
        max_length=100,
        default="Admin"
    )

    reading_time = models.PositiveIntegerField(
        default=5,
        help_text="Minutes"
    )

    views = models.PositiveIntegerField(
        default=0
    )

    featured = models.BooleanField(
        default=False
    )

    is_active = models.BooleanField(
        default=True
    )

    slot_position = models.PositiveIntegerField(
        default=0
    )

    # SEO

    meta_title = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    meta_description = models.TextField(
        blank=True,
        null=True
    )

    meta_keywords = models.TextField(
        blank=True,
        null=True,
        help_text="Comma separated keywords"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = [
            "slot_position",
            "-created_at"
        ]

    def save(self, *args, **kwargs):

        if not self.slug:
            self.slug = slugify(self.title)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title
    
    



class PageSEO(models.Model):

    PAGE_CHOICES = (
        ("home", "Home"),
        ("blog", "Blog Listing"),
        ("farmhouse", "Farmhouse"),
        ("about", "About"),
        ("contact", "Contact"),
    )

    page = models.CharField(max_length=50, choices=PAGE_CHOICES, unique=True)

    meta_title = models.CharField(max_length=255)
    meta_description = models.TextField()
    meta_keywords = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.page