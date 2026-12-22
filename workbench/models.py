from django.db import models


class WorkbenchMarker(models.Model):
    name = models.CharField(max_length=100)
