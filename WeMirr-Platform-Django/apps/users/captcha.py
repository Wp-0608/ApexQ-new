"""
WeMirr Platform Django - 滑块验证码生成器
兼容 tianai-captcha 格式
"""
import base64
import io
import random
import uuid
from PIL import Image, ImageDraw


class SliderCaptchaGenerator:
    """
    滑块验证码生成器
    兼容 tianai-captcha 格式
    文档: http://doc.captcha.tianai.cloud/
    """

    # 图片尺寸
    WIDTH = 280
    HEIGHT = 160
    SLIDER_WIDTH = 60
    SLIDER_HEIGHT = 60

    # 颜色配置
    COLORS = [
        (52, 152, 219),   # 蓝色
        (46, 204, 113),   # 绿色
        (155, 89, 182),   # 紫色
        (241, 196, 15),   # 黄色
        (230, 126, 34),   # 橙色
        (231, 76, 60),    # 红色
    ]

    def generate(self):
        """
        生成滑块验证码

        Returns:
            dict: tianai-captcha 格式的验证码数据
        """
        # 随机选择背景颜色
        bg_color = random.choice(self.COLORS)

        # 生成背景图片
        background = self._create_background(bg_color)

        # 随机生成滑块位置
        x = random.randint(self.SLIDER_WIDTH + 20, self.WIDTH - self.SLIDER_WIDTH - 20)
        y = random.randint(10, self.HEIGHT - self.SLIDER_HEIGHT - 10)

        # 创建滑块模板图片
        template = self._create_template(background, x, y)

        # 在背景图片上绘制滑块区域（镂空效果）
        self._draw_slider_hole(background, x, y)

        # 转换为 base64
        bg_base64 = self._image_to_base64(background)
        template_base64 = self._image_to_base64(template)

        # 生成验证码ID
        captcha_id = str(uuid.uuid4())

        return {
            'id': captcha_id,
            'type': 'SLIDER',
            'backgroundImage': bg_base64,
            'templateImage': template_base64,
            'backgroundImageWidth': self.WIDTH,
            'backgroundImageHeight': self.HEIGHT,
            'templateImageWidth': self.SLIDER_WIDTH,
            'templateImageHeight': self.SLIDER_HEIGHT,
            'backgroundImageTag': '',
            'templateImageTag': '',
            'data': {
                'randomY': y,
                'sliderX': x,
            },
        }

    def _create_background(self, bg_color):
        """
        创建背景图片
        """
        # 创建渐变背景
        img = Image.new('RGB', (self.WIDTH, self.HEIGHT), bg_color)
        draw = ImageDraw.Draw(img)

        # 添加渐变效果
        for i in range(self.HEIGHT):
            ratio = i / self.HEIGHT
            r = int(bg_color[0] * (1 - ratio * 0.3))
            g = int(bg_color[1] * (1 - ratio * 0.3))
            b = int(bg_color[2] * (1 - ratio * 0.3))
            draw.line([(0, i), (self.WIDTH, i)], fill=(r, g, b))

        # 添加一些装饰图形
        for _ in range(5):
            shape_color = (
                min(255, bg_color[0] + random.randint(20, 50)),
                min(255, bg_color[1] + random.randint(20, 50)),
                min(255, bg_color[2] + random.randint(20, 50)),
            )
            x1 = random.randint(0, self.WIDTH - 40)
            y1 = random.randint(0, self.HEIGHT - 40)
            x2 = x1 + random.randint(20, 40)
            y2 = y1 + random.randint(20, 40)

            if random.random() > 0.5:
                draw.ellipse([x1, y1, x2, y2], fill=shape_color)
            else:
                draw.rectangle([x1, y1, x2, y2], fill=shape_color)

        # 添加随机线条
        for _ in range(3):
            x1 = random.randint(0, self.WIDTH)
            y1 = random.randint(0, self.HEIGHT)
            x2 = random.randint(0, self.WIDTH)
            y2 = random.randint(0, self.HEIGHT)
            draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255), width=1)

        # 添加随机点
        for _ in range(30):
            x = random.randint(0, self.WIDTH)
            y = random.randint(0, self.HEIGHT)
            draw.point((x, y), fill=(255, 255, 255))

        return img

    def _create_template(self, background, x, y):
        """
        创建滑块模板图片
        """
        # 创建透明背景的模板图片
        template = Image.new('RGBA', (self.SLIDER_WIDTH, self.SLIDER_HEIGHT), (0, 0, 0, 0))

        # 从背景图片中裁剪滑块区域
        slider_region = background.crop((x, y, x + self.SLIDER_WIDTH, y + self.SLIDER_HEIGHT))

        # 创建圆角矩形遮罩
        mask = Image.new('L', (self.SLIDER_WIDTH, self.SLIDER_HEIGHT), 0)
        mask_draw = ImageDraw.Draw(mask)

        # 绘制圆角矩形
        radius = 8
        mask_draw.rounded_rectangle(
            [0, 0, self.SLIDER_WIDTH - 1, self.SLIDER_HEIGHT - 1],
            radius=radius,
            fill=255
        )

        # 应用遮罩
        template.paste(slider_region, (0, 0), mask)

        # 添加边框
        draw = ImageDraw.Draw(template)
        draw.rounded_rectangle(
            [0, 0, self.SLIDER_WIDTH - 1, self.SLIDER_HEIGHT - 1],
            radius=radius,
            outline=(255, 255, 255, 200),
            width=2
        )

        return template

    def _draw_slider_hole(self, background, x, y):
        """
        在背景图片上绘制滑块镂空区域
        """
        # 创建半透明覆盖层
        overlay = Image.new('RGBA', background.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        radius = 8
        overlay_draw.rounded_rectangle(
            [x, y, x + self.SLIDER_WIDTH, y + self.SLIDER_HEIGHT],
            radius=radius,
            fill=(0, 0, 0, 80)
        )

        # 合并图层
        background_rgba = background.convert('RGBA')
        background_rgba = Image.alpha_composite(background_rgba, overlay)
        
        # 转回 RGB
        bg_rgb = Image.new('RGB', background_rgba.size, (255, 255, 255))
        bg_rgb.paste(background_rgba, mask=background_rgba.split()[3])
        
        # 更新原图
        background.paste(bg_rgb)

        # 绘制边框
        draw = ImageDraw.Draw(background)
        draw.rounded_rectangle(
            [x, y, x + self.SLIDER_WIDTH, y + self.SLIDER_HEIGHT],
            radius=radius,
            outline=(255, 255, 255),
            width=2
        )

    def _image_to_base64(self, img):
        """
        将图片转换为 base64 字符串
        """
        buffer = io.BytesIO()
        
        # 如果是 RGBA 模式，保留透明通道
        if img.mode == 'RGBA':
            img.save(buffer, format='PNG')
        else:
            img.save(buffer, format='PNG')
        
        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode('utf-8')


# 全局实例
captcha_generator = SliderCaptchaGenerator()