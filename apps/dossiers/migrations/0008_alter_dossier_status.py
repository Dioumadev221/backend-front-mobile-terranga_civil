# Generated manually — réaligne les choix de Dossier.status avec les valeurs
# attendues par le frontend web (React) et l'app mobile (approved/completed),
# qui avaient été retirées par erreur dans 0006.
# Aucun changement de schéma DB (CharField inchangé) : choices est purement
# déclaratif côté Django, ce fichier garde juste l'état des migrations cohérent
# avec le modèle.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dossiers', '0007_remove_registrecivil_nom_complet_personne_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='dossier',
            name='status',
            field=models.CharField(
                choices=[
                    ('draft', 'Brouillon'),
                    ('submitted', 'Soumis'),
                    ('in_review', 'En vérification'),
                    ('generated', 'Généré'),
                    ('validated', 'Validé'),
                    ('delivered', 'Délivré'),
                    ('approved', 'Approuvé'),
                    ('completed', 'Terminé'),
                    ('rejected', 'Rejeté'),
                ],
                db_index=True,
                default='draft',
                max_length=20,
                verbose_name='Statut',
            ),
        ),
    ]
