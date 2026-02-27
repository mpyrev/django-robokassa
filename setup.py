#!/usr/bin/env python
# coding: utf-8
from setuptools import setup


setup(
    name='django3-robokassa',
    version='1.5',
    author='Kzilot',
    author_email='fadeev2012fadeev@gmail.com',

    packages=['robokassa', 'robokassa.migrations'],

    url='https://github.com/EugeneFadeev/django3-robokassa',
    license='MIT License',
    description='Приложение для интеграции платежной системы ROBOKASSA в проекты на Django 3.2–6.x.',

    install_requires=[
        'Django>=3.2'
    ],

    classifiers=[
        'Environment :: Web Environment',
        'Framework :: Django',
        'Framework :: Django :: 3.2',
        'Framework :: Django :: 4.2',
        'Framework :: Django :: 5.0',
        'Framework :: Django :: 6.0',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Topic :: Software Development :: Libraries :: Python Modules',
        'Natural Language :: Russian',
    ],
)
