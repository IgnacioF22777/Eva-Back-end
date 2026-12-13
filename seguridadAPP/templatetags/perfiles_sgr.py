from django import template

from seguridadAPP.perfiles import nombre_perfil

register = template.Library()

# {{ rol.name|nombre_perfil }} -> «Coordinador» en lugar de «Supervisor».
register.filter("nombre_perfil", nombre_perfil)
