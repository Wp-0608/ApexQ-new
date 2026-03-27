"""
WeMirr Platform Django - 用户序列化器
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from apps.users.models import UserProfile, UserSocial

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """
    用户序列化器
    """
    
    dept_name = serializers.CharField(source='dept.name', read_only=True, allow_null=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'nickname', 'real_name', 'email', 'phone',
            'avatar', 'gender', 'gender_display', 'tenant_id', 'dept_id',
            'dept_name', 'is_staff', 'is_active', 'last_login_ip',
            'last_login_time', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'tenant_id', 'last_login_ip', 'last_login_time',
            'created_at', 'updated_at'
        ]


class UserCreateSerializer(serializers.ModelSerializer):
    """
    用户创建序列化器
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        help_text='密码'
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        help_text='确认密码'
    )
    
    class Meta:
        model = User
        fields = [
            'username', 'password', 'password_confirm', 'nickname',
            'real_name', 'email', 'phone', 'avatar', 'gender',
            'tenant_id', 'dept_id', 'is_staff', 'is_active'
        ]
    
    def validate(self, attrs):
        """验证密码一致性"""
        if attrs.get('password') != attrs.get('password_confirm'):
            raise serializers.ValidationError({'password_confirm': '两次密码不一致'})
        return attrs
    
    def create(self, validated_data):
        """创建用户"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    用户更新序列化器
    """
    
    class Meta:
        model = User
        fields = [
            'nickname', 'real_name', 'email', 'phone', 'avatar',
            'gender', 'dept_id', 'is_staff', 'is_active'
        ]


class UserBriefSerializer(serializers.ModelSerializer):
    """
    用户简要信息序列化器
    """
    
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'avatar']


class UserProfileSerializer(serializers.ModelSerializer):
    """
    用户详情序列化器
    """
    
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'birthday', 'id_card', 'province', 'city',
            'address', 'job_number', 'position', 'signature'
        ]


class ChangePasswordSerializer(serializers.Serializer):
    """
    修改密码序列化器
    """
    
    old_password = serializers.CharField(
        required=True,
        write_only=True,
        help_text='原密码'
    )
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        validators=[validate_password],
        help_text='新密码'
    )
    new_password_confirm = serializers.CharField(
        required=True,
        write_only=True,
        help_text='确认新密码'
    )
    
    def validate_old_password(self, value):
        """验证原密码"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('原密码错误')
        return value
    
    def validate(self, attrs):
        """验证新密码一致性"""
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': '两次密码不一致'})
        return attrs
    
    def save(self, **kwargs):
        """保存新密码"""
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])  # type: ignore
        user.save()
        return user


class UserSocialSerializer(serializers.ModelSerializer):
    """
    用户社交账号序列化器
    """
    
    platform_display = serializers.CharField(source='get_platform_display', read_only=True)
    
    class Meta:
        model = UserSocial
        fields = [
            'id', 'platform', 'platform_display', 'openid', 'nickname',
            'avatar', 'created_at'
        ]
        read_only_fields = ['id', 'openid', 'created_at']


class LoginSerializer(serializers.Serializer):
    """
    登录序列化器
    """
    
    username = serializers.CharField(
        required=True,
        help_text='用户名/手机号/邮箱'
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        help_text='密码'
    )
    
    def validate(self, attrs):
        """验证登录"""
        from django.contrib.auth import authenticate
        
        username = attrs.get('username')
        password = attrs.get('password')
        
        user = authenticate(
            request=self.context.get('request'),
            username=username,
            password=password
        )
        
        if not user:
            raise serializers.ValidationError('用户名或密码错误')
        
        if not user.is_active:
            raise serializers.ValidationError('用户已被禁用')
        
        attrs['user'] = user
        return attrs


class TokenSerializer(serializers.Serializer):
    """
    Token 响应序列化器
    """
    
    access = serializers.CharField(help_text='访问令牌')
    refresh = serializers.CharField(help_text='刷新令牌')
    expires_in = serializers.IntegerField(help_text='过期时间(秒)')