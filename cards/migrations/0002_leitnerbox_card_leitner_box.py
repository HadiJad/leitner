from django.db import migrations, models
import django.db.models.deletion


def create_default_boxes(apps, schema_editor):
    """Give every existing card owner (and legacy ownerless cards) one
    default Leitner box, then attach all their cards to it."""
    LeitnerBox = apps.get_model('cards', 'LeitnerBox')
    Card = apps.get_model('cards', 'Card')
    User = apps.get_model('auth', 'User')

    owner_ids = set(
        Card.objects.exclude(owner=None).values_list('owner_id', flat=True)
    )
    # Legacy ownerless cards from before the multi-user feature.
    if Card.objects.filter(owner=None).exists():
        owner_ids.add(None)

    for owner_id in owner_ids:
        if owner_id is None:
            user = None
            name = 'My Box'
        else:
            user = User.objects.filter(pk=owner_id).first()
            if user is None:
                continue
            name = 'My Box'
        box = LeitnerBox.objects.create(owner=user, name=name)
        Card.objects.filter(owner=user).update(leitner_box=box)


class Migration(migrations.Migration):

    dependencies = [
        ('cards', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='LeitnerBox',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                    serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120)),
                ('interval_1', models.PositiveIntegerField(default=0)),
                ('interval_2', models.PositiveIntegerField(default=3)),
                ('interval_3', models.PositiveIntegerField(default=7)),
                ('interval_4', models.PositiveIntegerField(default=14)),
                ('interval_5', models.PositiveIntegerField(default=30)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('owner', models.ForeignKey(db_index=True, null=True,
                    blank=True, on_delete=django.db.models.deletion.CASCADE,
                    related_name='leitner_boxes', to='auth.user')),
            ],
        ),
        migrations.AddField(
            model_name='card',
            name='leitner_box',
            field=models.ForeignKey(blank=True, db_index=True, null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='cards', to='cards.leitnerbox',
                verbose_name='Leitner box'),
        ),
        migrations.RunPython(create_default_boxes, migrations.RunPython.noop),
    ]
