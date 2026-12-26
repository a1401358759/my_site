# -*- coding: utf-8 -*-
from django.core.validators import EmailValidator

email_validator = EmailValidator('请输入正确的email', 'invalid')
