from django.db import migrations


def clear_party(apps, schema_editor):
    """Remove party name and party position from profiles and the FAQ on existing databases."""
    Candidate = apps.get_model('candidate', 'Candidate')
    Candidate.objects.update(party_ne='', party_en='', position_ne='', position_en='')
    FAQ = apps.get_model('core', 'FAQ')
    for f in FAQ.objects.all():
        f.answer_ne = f.answer_ne.replace('राष्ट्रिय स्वतन्त्र पार्टीका बैतेश्वर–४ का सभापति ', '')
        f.answer_en = f.answer_en.replace(', Chairperson of the Rastriya Swatantra Party, Baiteshwor-4', '')
        f.save(update_fields=['answer_ne', 'answer_en'])


class Migration(migrations.Migration):
    dependencies = [('candidate', '0001_initial'), ('core', '0001_initial')]
    operations = [migrations.RunPython(clear_party, migrations.RunPython.noop)]
