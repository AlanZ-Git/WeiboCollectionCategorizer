"""
微博数据解析器
"""
import re
import json
from typing import Optional, Dict, List
from datetime import datetime

from core.models.weibo import Weibo
from core.models.media_file import MediaType


class WeiboParser:
    """微博数据解析器"""

    def __init__(self):
        """初始化解析器"""
        pass

    def parse(self, raw_data: Dict) -> Optional[Weibo]:
        """
        解析原始API数据为Weibo模型

        Args:
            raw_data: 从API获取的原始数据

        Returns:
            Optional[Weibo]: 微博实例,失败返回None
        """
        if not raw_data:
            return None

        try:
            # 提取用户信息
            user = raw_data.get('user', {})
            user_id = user.get('id')
            screen_name = user.get('screen_name')

            # 提取微博基本信息
            weibo_id = raw_data.get('id')
            bid = raw_data.get('bid')
            text = self._clean_text(raw_data.get('text', ''))

            if not all([user_id, weibo_id, bid]):
                raise ValueError("缺少必要字段: user_id, weibo_id 或 bid")

            # 构建source_url
            source_url = f"https://weibo.com/{user_id}/{bid}"

            # 判断是否为转发
            is_retweet = 'retweeted_status' in raw_data

            # 创建微博实例
            weibo = Weibo(
                user_id=user_id,
                weibo_id=weibo_id,
                bid=bid,
                screen_name=screen_name,
                text=text,
                source_url=source_url,
                is_retweet=is_retweet,
                raw_data=raw_data
            )

            # 解析话题标签
            weibo.topics = self._extract_topics(text)

            # 解析文章链接
            weibo.article_url = raw_data.get('article_url')

            # 解析发布时间
            weibo.publish_time = self._parse_publish_time(raw_data)

            # 如果是转发,解析转发信息
            if is_retweet:
                self._parse_retweet(raw_data, weibo)

            return weibo

        except Exception as e:
            raise Exception(f"解析微博数据失败: {e}")

    def _clean_text(self, html_text: str) -> str:
        """
        清理HTML标签,转换为纯文本

        Args:
            html_text: HTML文本

        Returns:
            str: 纯文本
        """
        # 移除HTML标签
        text = re.sub(r'<[^<]+?>', '', html_text)
        # 替换HTML实体
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        # 移除多余空白
        text = ' '.join(text.split())
        return text

    def _extract_topics(self, text: str) -> List[str]:
        """
        提取话题标签

        Args:
            text: 微博文本

        Returns:
            List[str]: 话题列表
        """
        topics = re.findall(r'#(.*?)#', text)
        return topics

    def _parse_publish_time(self, raw_data: Dict) -> Optional[datetime]:
        """
        解析发布时间

        Args:
            raw_data: 原始数据

        Returns:
            Optional[datetime]: 发布时间
        """
        created_at = raw_data.get('created_at')

        if created_at:
            try:
                # 尝试解析时间字符串
                # 格式示例: "Tue Jan 01 00:00:00 +0800 2024"
                return datetime.strptime(created_at, '%a %b %d %H:%M:%S %z %Y')
            except:
                pass

        return None

    def _parse_retweet(self, raw_data: Dict, weibo: Weibo):
        """
        解析转发微博信息

        Args:
            raw_data: 原始数据
            weibo: 微博实例
        """
        retweet_data = raw_data.get('retweeted_status', {})

        if retweet_data:
            retweet_user = retweet_data.get('user', {})

            weibo.retweet_id = retweet_data.get('bid')
            weibo.retweet_text = self._clean_text(retweet_data.get('text', ''))
            weibo.retweet_screen_name = retweet_user.get('screen_name')
            weibo.retweet_user_id = retweet_user.get('id')
            weibo.retweet_source_url = f"https://weibo.com/{retweet_user.get('id')}/{retweet_data.get('bid')}"

    def extract_media_urls(self, raw_data: Dict) -> Dict[str, List[str]]:
        """
        提取媒体文件URL (不下载)

        注意: 对于转发微博,优先提取原微博的媒体文件
        如果原微博无媒体,则提取转发微博本身添加的媒体

        Args:
            raw_data: 原始数据

        Returns:
            Dict: {
                'images': List[str],  # 仅普通图片,不包含LivePhoto的图片
                'videos': List[str],
                'livephotos': List[str]  # LivePhoto的视频URL
            }
        """
        media = {
            'images': [],
            'videos': [],
            'livephotos': []
        }

        # 如果是转发微博,优先提取原微博的媒体
        if 'retweeted_status' in raw_data:
            retweet_data = raw_data['retweeted_status']
            retweet_pic_ids = retweet_data.get('pic_ids', [])
            retweet_pics = retweet_data.get('pics', [])

            # 如果原微博有媒体文件,提取原微博的媒体
            if retweet_pic_ids or retweet_pics:
                pic_ids = retweet_pic_ids
                pics = retweet_pics
            else:
                # 原微博无媒体,使用转发微博本身的媒体
                pic_ids = raw_data.get('pic_ids', [])
                pics = raw_data.get('pics', [])
        else:
            # 非转发微博,使用自身的媒体
            pic_ids = raw_data.get('pic_ids', [])
            pics = raw_data.get('pics', [])

        # 收集LivePhoto的pid,用于从images中排除
        livephoto_pids = set()
        if pics:
            for pic in pics:
                if pic.get('type') == 'livephoto':
                    pid = pic.get('pid')
                    if pid:
                        livephoto_pids.add(pid)
                    # 添加LivePhoto视频URL
                    if 'videoSrc' in pic:
                        media['livephotos'].append(pic['videoSrc'])

        # 优先使用pic_ids来确保完整性(排除LivePhoto)
        if pic_ids:
            for pid in pic_ids:
                # 跳过LivePhoto的pid
                if pid in livephoto_pids:
                    continue

                # 检查是否在pics数组中有详细信息
                found = False
                if pics:
                    for pic in pics:
                        if pic.get('pid') == pid:
                            pic_type = pic.get('type', '')
                            if pic_type != 'video' and 'large' in pic and 'url' in pic['large']:
                                media['images'].append(pic['large']['url'])
                                found = True
                                break

                if not found:
                    # 对于pics数组中缺失的图片,构建URL
                    media['images'].append(self._build_image_url_from_pid(pid))
        elif pics:
            # 如果没有pic_ids,回退到使用pics数组(排除视频封面和LivePhoto)
            for pic in pics:
                pic_type = pic.get('type', '')
                pid = pic.get('pid')
                # 排除视频和LivePhoto
                if pic_type not in ['video', 'livephoto'] and 'large' in pic and 'url' in pic['large']:
                    media['images'].append(pic['large']['url'])

        # 提取视频URL (page_info)
        if 'page_info' in raw_data and raw_data['page_info']:
            page_info = raw_data['page_info']

            if page_info.get('type') == 'video':
                # 优先从 page_info.urls 获取视频URL（包含多个清晰度）
                if 'urls' in page_info and page_info['urls']:
                    urls = page_info['urls']
                    # 按清晰度优先级获取
                    for quality_key in ['mp4_1080p_mp4', 'mp4_720p_mp4', 'mp4_hd_mp4', 'mp4_ld_mp4']:
                        if quality_key in urls and urls[quality_key]:
                            media['videos'].append(urls[quality_key])
                            break
                else:
                    # 备选方案：从 media_info 获取
                    media_info = page_info.get('media_info', {})
                    # 优先获取高清版本
                    for video_key in ['stream_url_hd', 'stream_url']:
                        if video_key in media_info and media_info[video_key]:
                            media['videos'].append(media_info[video_key])
                            break

        return media

    def extract_livephoto_images(self, raw_data: Dict) -> List[str]:
        """
        提取LivePhoto的图片URL

        Args:
            raw_data: 原始数据

        Returns:
            List[str]: LivePhoto的图片URL列表(与livephotos视频URL一一对应)
        """
        livephoto_images = []

        # 如果是转发微博,使用原微博的媒体
        if 'retweeted_status' in raw_data:
            pics = raw_data['retweeted_status'].get('pics', [])
        else:
            pics = raw_data.get('pics', [])

        if pics:
            for pic in pics:
                if pic.get('type') == 'livephoto':
                    if 'large' in pic and 'url' in pic['large']:
                        livephoto_images.append(pic['large']['url'])

        return livephoto_images

    def _build_image_url_from_pid(self, pid: str) -> str:
        """
        从pic_id构建图片URL

        Args:
            pid: 图片ID

        Returns:
            str: 图片URL
        """
        # 使用简单的hash算法确定host编号
        host_num = (ord(pid[0]) % 4) + 1
        return f'https://wx{host_num}.sinaimg.cn/large/{pid}.jpg'

    def extract_image_metadata(self, raw_data: Dict) -> List[Dict]:
        """
        提取图片元数据(URL、尺寸等)

        注意: 对于转发微博,优先提取原微博的图片元数据

        Args:
            raw_data: 原始数据

        Returns:
            List[Dict]: 图片元数据列表
            [
                {
                    'url': str,
                    'width': int,
                    'height': int
                },
                ...
            ]
        """
        images = []

        # 如果是转发微博,优先提取原微博的媒体
        if 'retweeted_status' in raw_data:
            retweet_data = raw_data['retweeted_status']
            retweet_pic_ids = retweet_data.get('pic_ids', [])
            retweet_pics = retweet_data.get('pics', [])

            # 如果原微博有媒体文件,提取原微博的媒体
            if retweet_pic_ids or retweet_pics:
                pic_ids = retweet_pic_ids
                pics = retweet_pics
            else:
                # 原微博无媒体,使用转发微博本身的媒体
                pic_ids = raw_data.get('pic_ids', [])
                pics = raw_data.get('pics', [])
        else:
            # 非转发微博,使用自身的媒体
            pic_ids = raw_data.get('pic_ids', [])
            pics = raw_data.get('pics', [])

        # 构建已知的pic到metadata的映射
        known_pics = {}
        if pics:
            for pic in pics:
                pid = pic.get('pid')
                if pid and 'large' in pic and 'url' in pic['large']:
                    url = pic['large']['url']
                    width = None
                    height = None
                    if 'geo' in pic:
                        width = pic['geo'].get('width')
                        height = pic['geo'].get('height')

                    known_pics[pid] = {
                        'url': url,
                        'width': width,
                        'height': height
                    }

        # 优先使用pic_ids来确保完整性
        if pic_ids:
            for pid in pic_ids:
                if pid in known_pics:
                    # 使用已知的详细元数据
                    images.append(known_pics[pid])
                else:
                    # 对于pics数组中缺失的图片,构建URL
                    # 这种情况发生在图片数量较多时,API可能只返回部分图片的详细信息
                    images.append({
                        'url': self._build_image_url_from_pid(pid),
                        'width': None,
                        'height': None
                    })
        elif pics:
            # 如果没有pic_ids,回退到使用pics数组
            for pic_data in known_pics.values():
                images.append(pic_data)

        return images

    def get_best_video_urls(self, weibo_data: Dict) -> List[Dict]:
        """
        获取最佳视频链接 (为每个不同视频选择最高清晰度版本)

        Args:
            weibo_data: 微博数据

        Returns:
            List[Dict]: 视频信息列表,每个包含url, index, is_livephoto
        """
        video_infos = []
        video_groups = {}

        # 从pics数组中提取视频
        if 'pics' in weibo_data and weibo_data['pics']:
            for i, pic in enumerate(weibo_data['pics']):
                pic_type = pic.get('type', '')

                if pic_type in ['livephoto', 'video'] and 'videoSrc' in pic:
                    url = pic['videoSrc']
                    video_filename = url.split('/')[-1].split('?')[0]

                    # 提取分辨率
                    resolution = 0
                    if 'template=' in url:
                        try:
                            res_part = url.split('template=')[1].split('&')[0]
                            if 'x' in res_part:
                                width = int(res_part.split('x')[0])
                                resolution = width
                        except:
                            pass

                    # 保留最高清晰度版本
                    if video_filename not in video_groups or resolution > video_groups[video_filename]['resolution']:
                        video_groups[video_filename] = {
                            'url': url,
                            'resolution': resolution,
                            'index': i + 1,
                            'is_livephoto': pic_type == 'livephoto'
                        }

        # 收集结果
        for video_info in video_groups.values():
            video_infos.append({
                'url': video_info['url'],
                'index': video_info['index'],
                'is_livephoto': video_info['is_livephoto']
            })

        # 检查page_info中的视频
        if 'page_info' in weibo_data and weibo_data['page_info']:
            page_info = weibo_data['page_info']

            if page_info.get('type') == 'video':
                media_info = page_info.get('media_info', {})

                for video_key in ['mp4_hd_url', 'mp4_720p_mp4', 'mp4_1080p_mp4',
                                  'h265_mp4_hd', 'h265_mp4_ld']:
                    if video_key in media_info and media_info[video_key]:
                        video_infos.append({
                            'url': media_info[video_key],
                            'index': 0,
                            'is_livephoto': False
                        })
                        break

        return video_infos
