from djoser.serializers import UserSerializer


class CurrentUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = (*UserSerializer.Meta.fields, "is_staff")
        read_only_fields = (*UserSerializer.Meta.read_only_fields, "is_staff")
