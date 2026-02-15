# Generated migration: UserSettings, UserActionLog

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0002_product_image_and_image_url'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserSettings',
            fields=[
                ('user', models.OneToOneField(db_column='User_ID', on_delete=django.db.models.deletion.CASCADE, primary_key=True, serialize=False, to='shop.user')),
                ('theme', models.CharField(choices=[('dark', 'Тёмная'), ('light', 'Светлая'), ('system', 'Системная')], default='dark', max_length=20)),
                ('date_format', models.CharField(default='d.m.Y', max_length=30)),
                ('number_format', models.CharField(default='1.2', max_length=20)),
                ('page_size', models.PositiveIntegerField(default=20)),
                ('saved_filters', models.JSONField(blank=True, default=dict)),
            ],
            options={
                'db_table': 'UserSettings',
            },
        ),
        migrations.CreateModel(
            name='UserActionLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(max_length=50)),
                ('details', models.TextField(blank=True, null=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(blank=True, db_column='User_ID', null=True, on_delete=django.db.models.deletion.SET_NULL, to='shop.user')),
            ],
            options={
                'db_table': 'UserActionLog',
                'ordering': ['-created_at'],
            },
        ),
    ]
