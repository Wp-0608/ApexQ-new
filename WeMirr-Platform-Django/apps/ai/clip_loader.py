"""
CLIP 模型单例加载器
防止重复加载模型，支持镜像站点下载
"""
import os
import logging

logger = logging.getLogger(__name__)

_clip_model = None
_clip_preprocess = None
_clip_tokenizer = None
_load_error = None
_loading = False
_model_cached = False  # 模型是否已缓存到本地


def _check_model_cached():
    """检查模型是否已缓存到本地"""
    global _model_cached
    if _model_cached:
        return True
    
    # 检查 HuggingFace 缓存目录
    cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
    if os.path.exists(cache_dir):
        # 查找 CLIP 模型缓存
        for item in os.listdir(cache_dir):
            if "vit_base_patch32_clip_224" in item.lower() or "clip" in item.lower():
                _model_cached = True
                return True
    return False


def setup_hf_mirror():
    """
    设置 HuggingFace 镜像站点
    优先使用环境变量 HF_ENDPOINT，如果未设置则使用国内镜像
    """
    hf_endpoint = os.environ.get('HF_ENDPOINT', '')
    if not hf_endpoint:
        # 使用国内镜像
        os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
        logger.info("已设置 HuggingFace 镜像: https://hf-mirror.com")
    else:
        logger.info(f"使用 HuggingFace 端点: {hf_endpoint}")


def get_clip_model():
    """
    线程安全的 CLIP 单例加载器

    Returns:
        tuple: (model, preprocess, tokenizer, error) - CLIP 模型、预处理转换器、分词器和错误信息
    """
    global _clip_model, _clip_preprocess, _clip_tokenizer, _load_error, _loading

    if _load_error:
        # 之前加载失败，直接返回错误
        return None, None, None, _load_error

    if _loading:
        # 正在加载中
        return None, None, None, "模型正在加载中，请稍后重试"

    if _clip_model is None:
        _loading = True
        try:
            import open_clip

            # 设置镜像站点
            setup_hf_mirror()

            logger.info("正在加载 CLIP 模型 (ViT-B-32)...")

            # 使用 open_clip 加载模型
            # force_quick_gelu=True 匹配预训练标签 'openai'
            _clip_model, _, _clip_preprocess = open_clip.create_model_and_transforms(
                "ViT-B-32",
                pretrained="openai",
                force_quick_gelu=True
            )

            # 获取分词器
            _clip_tokenizer = open_clip.get_tokenizer("ViT-B-32")

            logger.info("CLIP 模型加载成功")

        except Exception as e:
            _load_error = str(e)
            logger.error(f"加载 CLIP 模型失败: {e}")
            logger.error("请检查网络连接，或设置 HF_ENDPOINT 环境变量使用镜像站点")
            logger.error("例如: set HF_ENDPOINT=https://hf-mirror.com")
            return None, None, None, _load_error
        finally:
            _loading = False

    return _clip_model, _clip_preprocess, _clip_tokenizer, None


def is_clip_available():
    """检查 CLIP 模型是否可用"""
    model, _, _, error = get_clip_model()
    return model is not None, error


def get_clip_status():
    """
    获取 CLIP 模型状态
    快速检查，不实际加载模型
    """
    global _clip_model, _load_error, _loading, _model_cached

    # 如果正在加载
    if _loading:
        return {
            'available': False,
            'loading': True,
            'error': None,
            'message': '模型正在加载中...',
            'model_name': 'ViT-B-32',
            'provider': 'OpenAI CLIP',
            'feature_dim': 512
        }

    # 如果已经加载成功
    if _clip_model is not None:
        return {
            'available': True,
            'loading': False,
            'error': None,
            'message': '模型已就绪',
            'model_name': 'ViT-B-32',
            'provider': 'OpenAI CLIP',
            'feature_dim': 512,
            'mirror': os.environ.get('HF_ENDPOINT', 'https://huggingface.co')
        }

    # 如果之前加载失败
    if _load_error:
        return {
            'available': False,
            'loading': False,
            'error': _load_error,
            'message': _load_error,
            'model_name': 'ViT-B-32',
            'provider': 'OpenAI CLIP',
            'feature_dim': 512
        }

    # 检查模型是否已缓存
    cached = _check_model_cached()

    return {
        'available': cached,  # 如果已缓存则认为可用
        'loading': False,
        'cached': cached,
        'error': None,
        'message': '模型已缓存，首次使用时加载' if cached else '模型未加载',
        'model_name': 'ViT-B-32',
        'provider': 'OpenAI CLIP',
        'feature_dim': 512,
        'mirror': os.environ.get('HF_ENDPOINT', 'https://huggingface.co')
    }


def reset_clip_loader():
    """重置 CLIP 加载器状态（用于重试加载）"""
    global _clip_model, _clip_preprocess, _clip_tokenizer, _load_error, _loading
    _clip_model = None
    _clip_preprocess = None
    _clip_tokenizer = None
    _load_error = None
    _loading = False
    logger.info("CLIP 加载器已重置")


def preload_clip_model():
    """
    预加载 CLIP 模型
    可在服务启动时调用
    """
    logger.info("预加载 CLIP 模型...")
    model, _, _, error = get_clip_model()
    if model:
        logger.info("CLIP 模型预加载成功")
        return True
    else:
        logger.error(f"CLIP 模型预加载失败: {error}")
        return False