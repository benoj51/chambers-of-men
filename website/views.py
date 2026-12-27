from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from crm.models import BlogPost, Event

from . import stories
from .forms import ContactForm, JoinForm


def _upcoming_events():
    return Event.objects.filter(
        is_published=True, date__gte=timezone.localdate()).order_by('date', 'time')


def home(request):
    """Landing page."""
    return render(request, 'website/home.html', {
        'events': _upcoming_events()[:2],
        'stories': stories.STORIES[:3],
        'form': JoinForm(auto_id='home_%s'),
    })


def about(request):
    """The mandate, vision, pillars and leadership."""
    return render(request, 'website/about.html')


def how_it_works(request):
    """One-to-one mentorship, Iron Circles and what joining involves."""
    return render(request, 'website/how_it_works.html')


def events(request):
    """Upcoming dates and the rhythm of gatherings."""
    return render(request, 'website/events.html', {'events': _upcoming_events()})


def media(request):
    """Testimony films and writing."""
    return render(request, 'website/media.html', {
        'stories': stories.STORIES,
        'posts': BlogPost.objects.filter(is_published=True).order_by('-published_date')[:3],
    })


def blog_list(request):
    """Blog listing page."""
    posts = BlogPost.objects.filter(is_published=True).order_by('-published_date')
    return render(request, 'website/blog_list.html', {'posts': posts})


def blog_detail(request, slug):
    """Individual blog post."""
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    return render(request, 'website/blog_detail.html', {'post': post})


def join(request):
    """The registration page. The form posts to signup."""
    route = request.GET.get('route')
    initial = {'route': route} if route in dict(JoinForm.ROUTE_CHOICES) else {}
    return render(request, 'website/join.html', {'form': JoinForm(initial=initial)})


def signup(request):
    """Handle a registration from any page."""
    if request.method != 'POST':
        return redirect('join')

    wants_json = request.headers.get('Accept') == 'application/json'
    form = JoinForm(request.POST)
    if form.is_valid():
        form.save()
        if wants_json:
            return JsonResponse({'status': 'success', 'message': 'Welcome to the Chambers, brother. A leader will be in touch.'})
        return redirect('join_thanks')

    if wants_json:
        return JsonResponse({
            'status': 'error', 'message': 'Please check the form.', 'errors': form.errors,
        }, status=400)
    return render(request, 'website/join.html', {'form': form}, status=400)


def join_thanks(request):
    return render(request, 'website/join_thanks.html')


def contact(request):
    """Contact page."""
    form = ContactForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect(reverse('contact') + '?sent=1')
        return render(request, 'website/contact.html', {'form': form}, status=400)
    return render(request, 'website/contact.html', {'form': form, 'sent': 'sent' in request.GET})


def privacy(request):
    return render(request, 'website/privacy.html')


def styleguide(request):
    """Brand v2 styleguide - live reference for palette, type, components."""
    return render(request, 'website/styleguide.html')


PUBLIC_PAGES = ['home', 'about', 'how_it_works', 'events', 'media', 'join', 'contact', 'privacy']


def robots(request):
    lines = ['User-agent: *', 'Disallow: /admin/', 'Disallow: /styleguide/', '',
             'Sitemap: ' + _absolute('sitemap')]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain')


def sitemap(request):
    urls = [_absolute(name) for name in PUBLIC_PAGES]
    urls += [_absolute('blog_detail', slug) for slug in
             BlogPost.objects.filter(is_published=True).values_list('slug', flat=True)]
    return render(request, 'website/sitemap.xml', {'urls': urls}, content_type='application/xml')


def _absolute(name, *args):
    return settings.SITE_URL + reverse(name, args=args)
