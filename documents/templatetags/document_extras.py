from django import template

register = template.Library()


@register.filter
def humanize_placeholder(value):
    """
    Convert placeholder names like 'nama_pejabat' to 'Nama Pejabat'.
    """
    if not value:
        return value
    return value.replace('_', ' ').title()
