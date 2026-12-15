from django.db import models

from froala_editor.fields import FroalaField


class Page(models.Model):
    title = models.CharField(max_length=200)
    content = FroalaField()

    def __str__(self):
        return self.title
