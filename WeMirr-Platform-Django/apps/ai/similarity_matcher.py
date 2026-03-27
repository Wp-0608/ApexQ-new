"""
相似度匹配器
用于计算图片之间的相似度
"""
import logging
from typing import List, Dict, Optional

import numpy as np

logger = logging.getLogger(__name__)


class SimilarityMatcher:
    """
    相似度匹配器
    用于计算图片之间的相似度
    """

    def __init__(self, extractor=None):
        """
        初始化相似度匹配器
        
        Args:
            extractor: ImageFeatureExtractor 实例
        """
        self.extractor = extractor

    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        计算两个向量之间的余弦相似度
        
        Args:
            vec1: 第一个向量
            vec2: 第二个向量
            
        Returns:
            float: 相似度值 (0-1)
        """
        try:
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            # 归一化
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            vec1 = vec1 / norm1
            vec2 = vec2 / norm2
            
            return float(np.dot(vec1, vec2))
        except Exception as e:
            logger.error(f"计算余弦相似度失败: {e}")
            return 0.0

    def color_similarity(self, colors1: List[Dict], colors2: List[Dict]) -> float:
        """
        计算两组颜色之间的相似度
        
        Args:
            colors1: 第一组颜色
            colors2: 第二组颜色
            
        Returns:
            float: 相似度值 (0-1)
        """
        try:
            if not colors1 or not colors2:
                return 0.0

            max_colors = max(len(colors1), len(colors2))
            total_similarity = 0.0

            for i in range(max_colors):
                if i < len(colors1) and i < len(colors2):
                    rgb1 = np.array(colors1[i]['rgb'])
                    rgb2 = np.array(colors2[i]['rgb'])
                    
                    # RGB 空间最大距离约为 441.67 (sqrt(255^2 * 3))
                    color_distance = np.linalg.norm(rgb1 - rgb2)
                    color_similarity = 1.0 - (color_distance / 441.67)

                    # 考虑颜色占比权重
                    weight1 = colors1[i]['percentage']
                    weight2 = colors2[i]['percentage']
                    avg_weight = (weight1 + weight2) / 2
                    total_similarity += color_similarity * avg_weight

            return float(min(total_similarity, 1.0))
        except Exception as e:
            logger.error(f"计算颜色相似度失败: {e}")
            return 0.0

    def shape_similarity(self, shape1: Dict, shape2: Dict) -> float:
        """
        计算形状特征之间的相似度
        
        Args:
            shape1: 第一个形状特征
            shape2: 第二个形状特征
            
        Returns:
            float: 相似度值 (0-1)
        """
        try:
            if not shape1 or not shape2:
                return 0.0

            key_features = [
                'edge_density', 'num_contours', 'avg_contour_area',
                'max_contour_area', 'avg_contour_length', 'complexity'
            ]

            similarities = []
            for feature in key_features:
                if feature in shape1 and feature in shape2:
                    val1, val2 = shape1[feature], shape2[feature]
                    max_val = max(abs(val1), abs(val2), 1.0)
                    similarity = 1.0 - min(abs(val1 - val2) / max_val, 1.0)
                    similarities.append(similarity)

            return float(np.mean(similarities)) if similarities else 0.0
        except Exception as e:
            logger.error(f"计算形状相似度失败: {e}")
            return 0.0

    def texture_similarity(self, texture1: Dict, texture2: Dict) -> float:
        """
        计算纹理特征之间的相似度
        
        Args:
            texture1: 第一个纹理特征
            texture2: 第二个纹理特征
            
        Returns:
            float: 相似度值 (0-1)
        """
        try:
            if not texture1 or not texture2:
                return 0.0

            key_features = ['contrast', 'dissimilarity', 'homogeneity', 'energy', 'correlation']

            similarities = []
            for feature in key_features:
                if feature in texture1 and feature in texture2:
                    val1, val2 = texture1[feature], texture2[feature]
                    max_val = max(abs(val1), abs(val2), 1.0)
                    similarity = 1.0 - min(abs(val1 - val2) / max_val, 1.0)
                    similarities.append(similarity)

            return float(np.mean(similarities)) if similarities else 0.0
        except Exception as e:
            logger.error(f"计算纹理相似度失败: {e}")
            return 0.0

    def overall_similarity(
        self,
        features1: Dict,
        features2: Dict,
        weights: Optional[Dict] = None
    ) -> Dict:
        """
        计算综合相似度（结合深度特征、颜色、形状、纹理）

        Args:
            features1: 第一个图片的特征信息
            features2: 第二个图片的特征信息
            weights: 各特征的权重配置

        Returns:
            Dict: 相似度详情
        """
        if weights is None:
            weights = {
                'clip': 0.5,      # CLIP 深度特征权重
                'color': 0.2,     # 颜色特征权重
                'shape': 0.15,    # 形状特征权重
                'texture': 0.15   # 纹理特征权重
            }

        similarities = {}
        total_weight = 0.0
        weighted_similarity = 0.0

        # CLIP 深度特征相似度
        if features1.get('feature_vector') and features2.get('feature_vector'):
            vec1 = np.array(features1['feature_vector'])
            vec2 = np.array(features2['feature_vector'])
            similarities['clip'] = self.cosine_similarity(vec1, vec2)
            total_weight += weights['clip']
            weighted_similarity += similarities['clip'] * weights['clip']

        # 颜色相似度
        if features1.get('dominant_colors') and features2.get('dominant_colors'):
            similarities['color'] = self.color_similarity(
                features1['dominant_colors'],
                features2['dominant_colors']
            )
            total_weight += weights['color']
            weighted_similarity += similarities['color'] * weights['color']

        # 形状相似度
        if features1.get('shape_features') and features2.get('shape_features'):
            similarities['shape'] = self.shape_similarity(
                features1['shape_features'],
                features2['shape_features']
            )
            total_weight += weights['shape']
            weighted_similarity += similarities['shape'] * weights['shape']

        # 纹理相似度
        if features1.get('texture_features') and features2.get('texture_features'):
            similarities['texture'] = self.texture_similarity(
                features1['texture_features'],
                features2['texture_features']
            )
            total_weight += weights['texture']
            weighted_similarity += similarities['texture'] * weights['texture']

        # 计算综合相似度
        overall = weighted_similarity / total_weight if total_weight > 0 else 0.0

        return {
            'overall': round(overall, 4),
            'details': similarities,
            'weights': weights
        }

    def find_similar_images(
        self,
        query_features: Dict,
        candidate_features_list: List[Dict],
        min_similarity: float = 0.3,
        max_results: int = 20,
        weights: Optional[Dict] = None
    ) -> List[Dict]:
        """
        从候选列表中找出相似的图片

        Args:
            query_features: 查询图片的特征
            candidate_features_list: 候选图片特征列表
            min_similarity: 最小相似度阈值
            max_results: 最大返回结果数
            weights: 特征权重配置

        Returns:
            List[Dict]: 相似图片列表，包含相似度信息
        """
        results = []

        for idx, candidate in enumerate(candidate_features_list):
            similarity_result = self.overall_similarity(
                query_features,
                candidate,
                weights=weights
            )

            if similarity_result['overall'] >= min_similarity:
                results.append({
                    'index': idx,
                    'id': candidate.get('id'),
                    'similarity': similarity_result['overall'],
                    'details': similarity_result['details'],
                    'features': candidate
                })

        # 按相似度排序
        results.sort(key=lambda x: x['similarity'], reverse=True)

        return results[:max_results]


# 全局单例
_matcher_instance = None


def get_matcher() -> SimilarityMatcher:
    """获取全局相似度匹配器实例"""
    global _matcher_instance
    if _matcher_instance is None:
        from .image_features import get_extractor
        _matcher_instance = SimilarityMatcher(get_extractor())
    return _matcher_instance