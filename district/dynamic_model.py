# -*- coding: utf-8 -*-
from django.db import models
'''
def create_model1(name, fields=None, app_label='', module='', options=None):
	    class Meta:	
		        pass
		if app_label:		
		        setattr(Meta, 'app_label', app_label)	
	    if options is not None:
		        for key, value in options.items():
			            setattr(Meta, key, value)	
	    attrs = {'__module__': module, 'Meta': Meta}	
	    if fields:
		        attrs.update(fields)	
	    return type(name, (models.Model,), attrs)
def install(custom_model):
	    from django.db import connection
	    from django.db.backends.base.schema import BaseDatabaseSchemaEditor
	    editor = BaseDatabaseSchemaEditor(connection)
	    try:
		        editor.create_model(model=custom_model) 
	    except AttributeError as aerror:
		        print(aerror)
'''