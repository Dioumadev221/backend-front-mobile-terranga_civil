"""
Serializers for Dossier and DossierComment.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import Dossier, DossierComment, RegistreCivil

User = get_user_model()


class DossierCommentSerializer(serializers.ModelSerializer):
    """Serializer for dossier comments."""
    author_name = serializers.CharField(source='author.full_name', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)

    class Meta:
        model = DossierComment
        fields = [
            'id',
            'dossier',
            'author',
            'author_name',
            'author_role',
            'content',
            'created_at',
        ]
        read_only_fields = ['id', 'author', 'author_name', 'author_role', 'created_at']


class DossierCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a dossier.

    Pour les dossiers adossés au Registre Civil (typiquement les extraits de
    naissance), le client transmet `numero_registre` / `annee_registre` (et
    optionnellement `date_naissance` pour confirmation). Le serializer
    retrouve alors l'enregistrement `RegistreCivil` correspondant, vérifie
    l'identité du demandeur, et remplit lui-même `metadata` à partir du
    registre — le client ne peut donc pas fournir/forger `metadata`.
    """
    numero_registre = serializers.CharField(write_only=True, required=False, allow_blank=True)
    annee_registre = serializers.IntegerField(write_only=True, required=False)
    date_naissance = serializers.DateField(write_only=True, required=False)

    class Meta:
        model = Dossier
        fields = [
            'type',
            'commune',
            'notes',
            'is_for_third_party',
            'third_party_cni',
            'third_party_relation',
            'numero_registre',
            'annee_registre',
            'date_naissance',
        ]

    def validate(self, attrs):
        numero_registre = attrs.pop('numero_registre', None)
        annee_registre = attrs.pop('annee_registre', None)
        date_naissance = attrs.pop('date_naissance', None)

        # Si le client ne fournit pas de numéro de registre, le dossier est
        # créé sans lien vers le Registre Civil (types non couverts par la
        # simulation du registre, ex: 'other').
        if not numero_registre and not annee_registre:
            return attrs

        if not numero_registre or not annee_registre:
            raise serializers.ValidationError({
                'numero_registre': "numero_registre et annee_registre sont requis ensemble.",
            })

        commune = attrs.get('commune')
        type_acte = attrs.get('type')
        if not commune or not type_acte:
            raise serializers.ValidationError({
                'commune': "commune et type sont requis pour vérifier le Registre Civil.",
            })

        try:
            registre = RegistreCivil.objects.get(
                numero_registre=numero_registre,
                annee_registre=annee_registre,
                commune=commune,
                type_acte=type_acte,
            )
        except RegistreCivil.DoesNotExist:
            raise serializers.ValidationError({
                'numero_registre': "Cet acte est introuvable dans le Registre Civil pour cette commune.",
            })

        user = self.context['request'].user
        is_for_third_party = attrs.get('is_for_third_party', False)

        if is_for_third_party:
            if not getattr(user, 'profile', None) or not user.profile.cni_number:
                raise serializers.ValidationError({
                    'third_party_cni': "Votre profil doit contenir un numéro de CNI valide pour faire une demande pour autrui.",
                })
        else:
            user_nom = user.full_name.lower().strip()
            registre_nom = f"{registre.prenoms_enfant} {registre.nom_enfant}".lower().strip()
            if user_nom not in registre_nom and registre_nom not in user_nom:
                raise serializers.ValidationError({
                    'numero_registre': "Les noms sur cet acte ne correspondent pas à votre identité.",
                })

        if date_naissance and date_naissance != registre.date_naissance_personne:
            raise serializers.ValidationError({
                'date_naissance': "La date de naissance ne correspond pas à celle du Registre Civil.",
            })

        attrs['_registre'] = registre
        return attrs

    def create(self, validated_data):
        registre = validated_data.pop('_registre', None)
        validated_data['citizen'] = self.context['request'].user
        validated_data['status'] = Dossier.Status.DRAFT

        if registre is not None:
            validated_data['metadata'] = {
                'numero_registre': registre.numero_registre,
                'annee_registre': registre.annee_registre,
                'prenoms_enfant': registre.prenoms_enfant,
                'nom_enfant': registre.nom_enfant,
                'date_naissance_personne': registre.date_naissance_personne.isoformat(),
                'date_naissance_verification': registre.date_naissance_personne.isoformat(),
                'heure_naissance': registre.heure_naissance.strftime('%H:%M') if registre.heure_naissance else None,
                'sexe': registre.sexe,
                'lieu_naissance': registre.lieu_naissance,
                'prenom_pere': registre.prenom_pere,
                'prenom_mere': registre.prenom_mere,
                'nom_mere': registre.nom_mere,
                'est_jugement_suppletif': registre.jugement_suppletif,
                'numero_jugement': registre.numero_jugement,
            }

        return super().create(validated_data)


class DossierListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for dossier lists."""
    citizen_name = serializers.CharField(source='citizen.full_name', read_only=True)
    agent_name = serializers.CharField(source='assigned_agent.full_name', read_only=True, default=None)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    commune_name = serializers.CharField(source='commune.name', read_only=True)

    class Meta:
        model = Dossier
        fields = [
            'id',
            'reference',
            'type',
            'type_display',
            'status',
            'status_display',
            'citizen',
            'citizen_name',
            'assigned_agent',
            'agent_name',
            'commune',
            'commune_name',
            'is_for_third_party',
            'metadata',
            'submitted_at',
            'created_at',
        ]
        read_only_fields = fields


class DossierDetailSerializer(serializers.ModelSerializer):
    """Full serializer for dossier detail with comments."""
    citizen_name = serializers.CharField(source='citizen.full_name', read_only=True)
    citizen_email = serializers.CharField(source='citizen.email', read_only=True)
    agent_name = serializers.CharField(source='assigned_agent.full_name', read_only=True, default=None)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    commune_name = serializers.CharField(source='commune.name', read_only=True)
    comments = DossierCommentSerializer(many=True, read_only=True)
    document_count = serializers.SerializerMethodField()

    class Meta:
        model = Dossier
        fields = [
            'id',
            'reference',
            'type',
            'type_display',
            'status',
            'status_display',
            'citizen',
            'citizen_name',
            'citizen_email',
            'assigned_agent',
            'agent_name',
            'commune',
            'commune_name',
            'notes',
            'is_for_third_party',
            'third_party_cni',
            'third_party_relation',
            'metadata',
            'rejection_reason',
            'submitted_at',
            'reviewed_at',
            'completed_at',
            'comments',
            'document_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_document_count(self, obj):
        return obj.documents.count() if hasattr(obj, 'documents') else 0


class DossierUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating dossier (limited fields)."""

    class Meta:
        model = Dossier
        fields = ['notes']


class DossierAssignSerializer(serializers.Serializer):
    """Serializer for assigning an agent to a dossier."""
    agent_id = serializers.UUIDField(required=True)

    def validate_agent_id(self, value):
        try:
            agent = User.objects.get(id=value)
            if agent.role not in ['reception_agent', 'verification_agent', 'civil_admin', 'super_admin']:
                raise serializers.ValidationError(
                    'L\'utilisateur n\'est pas un agent administratif.'
                )
        except User.DoesNotExist:
            raise serializers.ValidationError('Agent non trouvé.')
        return value


class DossierRejectSerializer(serializers.Serializer):
    """Serializer for rejecting a dossier with reason."""
    rejection_reason = serializers.CharField(required=True, min_length=10)
