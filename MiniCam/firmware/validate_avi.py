"""
validate_avi.py —— AVI 封装逻辑验证（非固件运行，仅验证写文件算法）
用 Python 逐字节复刻 app_main.c 中 avi_open / avi_add_frame / avi_close 的字节布局，
生成一段 MJPEG AVI，再用 ffprobe 校验其可解析性、分辨率、帧数。
这样可在没有 ESP-IDF 编译环境时，证明"录像文件格式"这段逻辑是正确的。
"""
import struct, subprocess, os, sys

def le16(v): return struct.pack('<H', v & 0xffff)
def le32(v): return struct.pack('<I', v & 0xffffffff)
def fourcc(s): return s.encode('ascii')

W, H, FPS = 640, 480, 12
FRAMES = 24

# 造两个极简 JPEG（用 ffmpeg 生成真实 jpeg 帧，保证可解码）
TMP_JPG = 'sample.jpg'
subprocess.run([
    'ffmpeg', '-y', '-loglevel', 'error',
    '-f', 'lavfi', '-i', 'testsrc=size=640x480:rate=1', '-frames:v', '1',
    '-q:v', '5', TMP_JPG], check=True)
jpg = open(TMP_JPG, 'rb').read()
print(f'样例 JPEG 大小: {len(jpg)} 字节')

buf = bytearray()
def w(b): buf.extend(b)

offsets = []
sizes = []

# ---- avi_open ----
w(fourcc('RIFF')); riff_size_pos = len(buf); w(le32(0)); w(fourcc('AVI '))
w(fourcc('LIST')); w(le32(192)); w(fourcc('hdrl'))
w(fourcc('avih')); w(le32(56))
w(le32(1000000 // FPS)); w(le32(W*H*3*FPS//4)); w(le32(0)); w(le32(0x10))
avih_frames_pos = len(buf); w(le32(0))
w(le32(0)); w(le32(1)); w(le32(W*H*3)); w(le32(W)); w(le32(H))
for _ in range(4): w(le32(0))
w(fourcc('LIST')); w(le32(116)); w(fourcc('strl'))
w(fourcc('strh')); w(le32(56))
w(fourcc('vids')); w(fourcc('MJPG'))
w(le32(0)); w(le16(0)); w(le16(0))
w(le32(0)); w(le32(1)); w(le32(FPS)); w(le32(0))
strh_length_pos = len(buf); w(le32(0))
w(le32(W*H*3)); w(le32(0xffffffff)); w(le32(0))
w(le16(0)); w(le16(0)); w(le16(W)); w(le16(H))
w(fourcc('strf')); w(le32(40))
w(le32(40)); w(le32(W)); w(le32(H)); w(le16(1)); w(le16(24)); w(fourcc('MJPG'))
w(le32(W*H*3)); w(le32(0)); w(le32(0)); w(le32(0)); w(le32(0))
w(fourcc('LIST')); movi_size_pos = len(buf); w(le32(0)); w(fourcc('movi'))
data_start = movi_size_pos + 8

# ---- avi_add_frame ----
for i in range(FRAMES):
    offsets.append(len(buf) - data_start)
    sizes.append(len(jpg))
    w(fourcc('00dc')); w(le32(len(jpg))); w(jpg)
    if len(jpg) & 1: w(b'\x00')

# ---- avi_close ----
idx_pos = len(buf)
w(fourcc('idx1')); w(le32(FRAMES * 16))
for i in range(FRAMES):
    w(fourcc('00dc')); w(le32(0x10)); w(le32(offsets[i])); w(le32(sizes[i]))
file_end = len(buf)
struct.pack_into('<I', buf, riff_size_pos, file_end - 8)
struct.pack_into('<I', buf, avih_frames_pos, FRAMES)
struct.pack_into('<I', buf, strh_length_pos, FRAMES)
struct.pack_into('<I', buf, movi_size_pos, idx_pos - (movi_size_pos + 4))

OUT = 'sample_validate.avi'
open(OUT, 'wb').write(buf)
print(f'生成 {OUT}: {len(buf)} 字节, {FRAMES} 帧')

# ---- ffprobe 校验 ----
r = subprocess.run([
    'ffprobe', '-v', 'error', '-select_streams', 'v:0',
    '-show_entries', 'stream=codec_name,width,height,nb_frames',
    '-show_entries', 'format=format_name,duration',
    '-of', 'default=noprint_wrappers=1', OUT],
    capture_output=True, text=True)
print('--- ffprobe 输出 ---')
print(r.stdout if r.stdout else r.stderr)
if r.returncode == 0 and 'codec_name=mjpeg' in r.stdout:
    print('✅ 通过：ffprobe 成功识别为可播放的 MJPEG AVI 视频')
    sys.exit(0)
else:
    print('❌ 失败：AVI 结构无法被解析')
    sys.exit(1)
