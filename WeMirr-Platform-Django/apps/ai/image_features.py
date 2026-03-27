"""
图像特征提取器
使用 OpenAI CLIP 模型提取图片的深度学习特征向量
"""
import os
import logging
from typing import List, Dict, Optional

import numpy as np
from PIL import Image as PILImage

logger = logging.getLogger(__name__)


class ImageFeatureExtractor:
    """
    图像特征提取器
    使用 OpenAI CLIP 模型提取图片的深度学习特征向量
    """

    def __init__(self):
        """初始化 CLIP 模型"""
        self.device = "cpu"  # 默认使用 CPU
        self.model = None
        self.preprocess = None
        self.tokenizer = None
        self._load_model()

    def _load_model(self):
        """加载 CLIP 模型"""
        try:
            import torch
            
            # 检查是否有可用的 GPU
            if torch.cuda.is_available():
                self.device = "cuda"
                logger.info(f"检测到 GPU: {torch.cuda.get_device_name(0)}")
            
            # 从单例加载器获取模型
            from .clip_loader import get_clip_model
            
            self.model, self.preprocess, self.tokenizer, error = get_clip_model()
            
            if error:
                logger.error(f"CLIP 模型加载失败: {error}")
                return
            
            if self.model:
                self.model = self.model.to(self.device)
                self.model.eval()
                logger.info(f"CLIP 模型加载成功，设备: {self.device}")
            
        except ImportError as e:
            logger.error(f"缺少依赖: {e}")
        except Exception as e:
            logger.error(f"加载 CLIP 模型失败: {str(e)}")

    def is_available(self) -> bool:
        """检查模型是否可用"""
        return self.model is not None and self.preprocess is not None

    def extract_clip_features(self, image_path: str) -> Optional[np.ndarray]:
        """
        使用 CLIP 模型提取图片特征向量

        Args:
            image_path: 图片文件路径

        Returns:
            numpy.ndarray: 512维特征向量，失败返回 None
        """
        if not self.is_available():
            logger.warning("CLIP 模型不可用")
            return None

        if not os.path.exists(image_path):
            logger.error(f"图片文件不存在: {image_path}")
            return None

        try:
            import torch

            # 加载并预处理图片
            image = PILImage.open(image_path)
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # 应用 CLIP 预处理
            image_input = self.preprocess(image).unsqueeze(0).to(self.device)  # type: ignore

            # 提取特征向量
            with torch.no_grad():
                image_features = self.model.encode_image(image_input)  # type: ignore

            # 转换为 numpy 数组并归一化
            features = image_features.cpu().numpy()[0]
            features = features / np.linalg.norm(features)

            return features

        except Exception as e:
            logger.error(f"提取 CLIP 特征失败: {str(e)}")
            return None

    def extract_clip_features_from_pil(self, image: PILImage.Image) -> Optional[np.ndarray]:
        """
        从 PIL Image 对象提取 CLIP 特征

        Args:
            image: PIL Image 对象

        Returns:
            numpy.ndarray: 512维特征向量，失败返回 None
        """
        if not self.is_available():
            return None

        try:
            import torch

            if image.mode != 'RGB':
                image = image.convert('RGB')

            image_input = self.preprocess(image).unsqueeze(0).to(self.device)  # type: ignore

            with torch.no_grad():
                image_features = self.model.encode_image(image_input)  # type: ignore

            features = image_features.cpu().numpy()[0]
            features = features / np.linalg.norm(features)

            return features

        except Exception as e:
            logger.error(f"提取 CLIP 特征失败: {str(e)}")
            return None

    def extract_dominant_colors(self, image_path: str, n_colors: int = 5) -> Optional[List[Dict]]:
        """
        提取图片的主要颜色

        Args:
            image_path: 图片文件路径
            n_colors: 要提取的颜色数量

        Returns:
            List[Dict]: 颜色列表，每个颜色包含 RGB 值和占比
        """
        try:
            from sklearn.cluster import KMeans

            if not os.path.exists(image_path):
                return None

            image = PILImage.open(image_path)
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # 调整图片大小以加速处理
            image = image.resize((100, 100))
            pixels = np.array(image).reshape(-1, 3)

            # K-means 聚类提取主要颜色
            kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
            kmeans.fit(pixels)

            colors = kmeans.cluster_centers_.astype(int)
            labels = kmeans.labels_
            color_counts = np.bincount(labels, minlength=n_colors)
            total_pixels = len(labels)

            color_features = []
            for i in range(n_colors):
                rgb = colors[i].tolist()
                percentage = float(color_counts[i] / total_pixels)
                color_features.append({
                    'rgb': rgb,
                    'hex': '#{:02x}{:02x}{:02x}'.format(*rgb),
                    'percentage': round(percentage, 4)
                })

            # 按占比排序
            color_features.sort(key=lambda x: x['percentage'], reverse=True)
            return color_features

        except ImportError:
            logger.warning("scikit-learn 未安装，无法提取颜色特征")
            return None
        except Exception as e:
            logger.error(f"提取颜色特征失败: {str(e)}")
            return None

    def extract_shape_features(self, image_path: str) -> Optional[Dict]:
        """
        提取图片的形状特征（基于边缘检测和轮廓分析）
        """
        try:
            import cv2

            if not os.path.exists(image_path):
                return None

            image = cv2.imread(image_path)
            if image is None:
                return None

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_pixels = np.sum(edges > 0)

            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contour_areas = [cv2.contourArea(c) for c in contours]
            contour_lengths = [cv2.arcLength(c, True) for c in contours]

            return {
                'edge_density': float(edge_pixels / (gray.shape[0] * gray.shape[1])),
                'num_contours': len(contours),
                'avg_contour_area': float(np.mean(contour_areas)) if contour_areas else 0.0,
                'max_contour_area': float(np.max(contour_areas)) if contour_areas else 0.0,
                'avg_contour_length': float(np.mean(contour_lengths)) if contour_lengths else 0.0,
                'complexity': float(np.std(contour_lengths)) if contour_lengths else 0.0
            }

        except ImportError:
            logger.warning("OpenCV 未安装，无法提取形状特征")
            return None
        except Exception as e:
            logger.error(f"提取形状特征失败: {str(e)}")
            return None

    def extract_texture_features(self, image_path: str) -> Optional[Dict]:
        """
        提取图片的纹理特征（基于灰度共生矩阵）
        """
        try:
            import cv2
            from skimage.feature import graycomatrix, graycoprops

            if not os.path.exists(image_path):
                return None

            image = cv2.imread(image_path)
            if image is None:
                return None

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # 计算灰度共生矩阵
            glcm = graycomatrix(
                gray,
                distances=[1],
                angles=[0, np.pi/4, np.pi/2, 3*np.pi/4],
                levels=256,
                symmetric=True,
                normed=True
            )

            return {
                'contrast': float(graycoprops(glcm, 'contrast').mean()),
                'dissimilarity': float(graycoprops(glcm, 'dissimilarity').mean()),
                'homogeneity': float(graycoprops(glcm, 'homogeneity').mean()),
                'energy': float(graycoprops(glcm, 'energy').mean()),
                'correlation': float(graycoprops(glcm, 'correlation').mean())
            }

        except ImportError:
            logger.warning("scikit-image 未安装，无法提取纹理特征")
            return None
        except Exception as e:
            logger.error(f"提取纹理特征失败: {str(e)}")
            return None

    def extract_all_features(self, image_path: str) -> Dict:
        """
        提取图片的所有特征

        Args:
            image_path: 图片文件路径

        Returns:
            Dict: 包含所有特征的字典
        """
        features = {}

        # CLIP 深度特征
        clip_features = self.extract_clip_features(image_path)
        if clip_features is not None:
            features['feature_vector'] = clip_features.tolist()
            features['feature_vector_dim'] = len(clip_features)

        # 颜色特征
        color_features = self.extract_dominant_colors(image_path)
        if color_features is not None:
            features['dominant_colors'] = color_features

        # 形状特征
        shape_features = self.extract_shape_features(image_path)
        if shape_features is not None:
            features['shape_features'] = shape_features

        # 纹理特征
        texture_features = self.extract_texture_features(image_path)
        if texture_features is not None:
            features['texture_features'] = texture_features

        return features


# 全局单例
_extractor_instance = None


def get_extractor() -> ImageFeatureExtractor:
    """获取全局特征提取器实例"""
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = ImageFeatureExtractor()
    return _extractor_instance