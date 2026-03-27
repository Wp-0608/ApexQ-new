"""
感知哈希工具
用于图片相似度检测，支持压缩/缩放/格式转换后的去重

包含三种哈希算法：
1. aHash (Average Hash) - 平均哈希，速度最快
2. pHash (Perceptual Hash) - 感知哈希，精度较高
3. dHash (Difference Hash) - 差异哈希，平衡速度和精度
"""
import logging
from typing import Optional, Tuple, List, Any
from PIL import Image
import numpy as np

logger = logging.getLogger(__name__)


def resize_image(image: Image.Image, size: Tuple[int, int]) -> Image.Image:
    """调整图片大小"""
    return image.resize(size, Image.Resampling.LANCZOS)


def to_grayscale(image: Image.Image) -> Image.Image:
    """转换为灰度图"""
    return image.convert('L')


def get_pixels(image: Image.Image) -> np.ndarray:
    """获取像素数组"""
    return np.array(image)


def compute_ahash(image: Image.Image, hash_size: int = 8) -> Optional[str]:
    """
    计算平均哈希 (aHash)
    
    原理：
    1. 缩小图片到 hash_size x hash_size
    2. 转为灰度
    3. 计算平均像素值
    4. 每个像素与平均值比较，生成二进制哈希
    
    优点：速度最快
    缺点：对旋转、缩放敏感
    """
    try:
        # 缩小并转灰度
        image = resize_image(image, (hash_size, hash_size))
        image = to_grayscale(image)
        pixels = get_pixels(image)
        
        # 计算平均值
        avg = pixels.mean()
        
        # 生成哈希
        diff = pixels > avg
        hash_str = ''.join(['1' if x else '0' for x in diff.flatten()])
        
        # 转为十六进制
        return hex(int(hash_str, 2))[2:].zfill(hash_size * hash_size // 4)
        
    except Exception as e:
        logger.error(f"计算 aHash 失败: {e}")
        return None


def compute_phash(image: Image.Image, hash_size: int = 8, highfreq_factor: int = 4) -> Optional[str]:
    """
    计算感知哈希 (pHash)
    
    原理：
    1. 缩小图片（比目标稍大）
    2. 转为灰度
    3. 计算 DCT（离散余弦变换）
    4. 取左上角低频部分
    5. 计算中值，生成哈希
    
    优点：对压缩、缩放、格式转换有较好的容忍度
    缺点：计算稍慢
    """
    try:
        import scipy.fftpack
        
        img_size = hash_size * highfreq_factor
        image = resize_image(image, (img_size, img_size))
        image = to_grayscale(image)
        pixels = get_pixels(image)
        
        # 计算 DCT
        dct = scipy.fftpack.dct(scipy.fftpack.dct(pixels, axis=0), axis=1)
        
        # 取左上角低频部分
        dct_low = dct[:hash_size, :hash_size]
        
        # 排除 DC 分量，计算中值
        dct_low_flat = dct_low.flatten()
        median = np.median(dct_low_flat[1:])  # 排除第一个（DC分量）
        
        # 生成哈希
        diff = dct_low > median
        hash_str = ''.join(['1' if x else '0' for x in diff.flatten()])
        
        return hex(int(hash_str, 2))[2:].zfill(hash_size * hash_size // 4)
        
    except ImportError:
        logger.warning("scipy 未安装，回退到 aHash")
        return compute_ahash(image, hash_size)
    except Exception as e:
        logger.error(f"计算 pHash 失败: {e}")
        return compute_ahash(image, hash_size)


def compute_dhash(image: Image.Image, hash_size: int = 8) -> Optional[str]:
    """
    计算差异哈希 (dHash)
    
    原理：
    1. 缩小图片到 (hash_size+1) x hash_size
    2. 转为灰度
    3. 比较相邻像素，生成哈希
    
    优点：速度和精度平衡
    缺点：对旋转敏感
    """
    try:
        # 缩小（宽度多1）
        image = resize_image(image, (hash_size + 1, hash_size))
        image = to_grayscale(image)
        pixels = get_pixels(image)
        
        # 比较相邻像素
        diff = pixels[:, 1:] > pixels[:, :-1]
        hash_str = ''.join(['1' if x else '0' for x in diff.flatten()])
        
        return hex(int(hash_str, 2))[2:].zfill(hash_size * hash_size // 4)
        
    except Exception as e:
        logger.error(f"计算 dHash 失败: {e}")
        return None


def hamming_distance(hash1: str, hash2: str) -> float:
    """
    计算两个哈希的汉明距离
    
    汉明距离：两个等长字符串对应位置不同字符的个数
    
    经验值：
    - 距离 <= 5：非常相似（可能是同一张图片）
    - 距离 <= 10：相似
    - 距离 > 10：不同图片
    """
    if not hash1 or not hash2:
        return float('inf')
    
    if len(hash1) != len(hash2):
        return float('inf')
    
    # 转为二进制比较
    try:
        n1 = int(hash1, 16)
        n2 = int(hash2, 16)
        return bin(n1 ^ n2).count('1')
    except ValueError:
        # 直接字符比较
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))


def compute_similarity(hash1: str, hash2: str) -> float:
    """
    计算两个哈希的相似度（0-1）
    
    1 表示完全相同，0 表示完全不同
    """
    if not hash1 or not hash2:
        return 0.0
    
    distance = hamming_distance(hash1, hash2)
    max_distance = len(hash1) * 4  # 每个十六进制字符4位
    
    return 1.0 - (distance / max_distance)


def compute_image_hash(image_path: str, method: str = 'phash') -> Optional[str]:
    """
    计算图片的感知哈希
    
    Args:
        image_path: 图片文件路径
        method: 哈希方法 ('ahash', 'phash', 'dhash')
    
    Returns:
        16位十六进制哈希字符串
    """
    try:
        image = Image.open(image_path)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        if method == 'ahash':
            return compute_ahash(image)
        elif method == 'dhash':
            return compute_dhash(image)
        else:  # 默认使用 phash
            return compute_phash(image)
            
    except Exception as e:
        logger.error(f"计算图片哈希失败: {e}")
        return None


def compute_image_hash_from_pil(image: Image.Image, method: str = 'phash') -> Optional[str]:
    """
    从 PIL Image 对象计算感知哈希
    
    Args:
        image: PIL Image 对象
        method: 哈希方法 ('ahash', 'phash', 'dhash')
    
    Returns:
        16位十六进制哈希字符串
    """
    try:
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        if method == 'ahash':
            return compute_ahash(image)
        elif method == 'dhash':
            return compute_dhash(image)
        else:
            return compute_phash(image)
            
    except Exception as e:
        logger.error(f"计算图片哈希失败: {e}")
        return None


def find_similar_images(target_hash: str, hash_list: List[Tuple[str, Any]], threshold: int = 10) -> List[dict]:
    """
    在哈希列表中查找相似图片
    
    Args:
        target_hash: 目标图片哈希
        hash_list: 哈希列表，每个元素为 (hash, metadata)
        threshold: 汉明距离阈值，默认10
    
    Returns:
        相似图片列表，每个元素包含 metadata, distance, similarity
    """
    results = []
    
    for hash_val, metadata in hash_list:
        distance = hamming_distance(target_hash, hash_val)
        if distance <= threshold:
            results.append({
                'metadata': metadata,
                'distance': distance,
                'similarity': compute_similarity(target_hash, hash_val),
            })
    
    # 按距离排序
    results.sort(key=lambda x: x['distance'])
    return results


# 便捷函数
def get_perceptual_hash(image_path: str) -> Optional[str]:
    """获取图片的感知哈希（pHash）"""
    return compute_image_hash(image_path, method='phash')


def get_perceptual_hash_from_pil(image: Image.Image) -> Optional[str]:
    """从 PIL Image 获取感知哈希（pHash）"""
    return compute_image_hash_from_pil(image, method='phash')


def is_similar_image(hash1: str, hash2: str, threshold: int = 10) -> bool:
    """判断两个图片是否相似"""
    return hamming_distance(hash1, hash2) <= threshold