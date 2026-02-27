#!/usr/bin/env python
# coding: utf-8
import os
import django
from django.conf import settings
from django.core.management import call_command

import robokassa

settings.configure(
    INSTALLED_APPS=('robokassa',),
    DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
        },
    },
    DEFAULT_AUTO_FIELD='django.db.models.AutoField',
    TEMPLATES=[
        {
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'DIRS': [os.path.join(os.path.dirname(robokassa.__file__), 'templates')],
            'APP_DIRS': True,
            'OPTIONS': {
                'context_processors': [],
            },
        },
    ],

    ROBOKASSA_LOGIN='test_login',
    ROBOKASSA_PASSWORD1='test_password',
    ROBOKASSA_PASSWORD2='test_password2',
    ROBOKASSA_EXTRA_PARAMS=['param1', 'param2'],
)

django.setup()

if __name__ == "__main__":
    call_command('test', 'robokassa')
