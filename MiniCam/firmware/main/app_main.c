/*
 * MiniCam 固件 (ESP-IDF, ESP32-S3-MINI-1-N4R2)
 * ------------------------------------------------------------------
 * 功能：按一下开机并开始录像 -> JPEG 视频写入 microSD -> 再按一下停止并关机
 *      不录音（硬件无麦克风）、电池供电、深度睡眠省电。
 *
 * 【引脚映射全部来自本项目原理图，非杜撰】
 *   摄像头 DVP : D0..D7 = GPIO1..8, XCLK=9, PCLK=10, VSYNC=11, HREF=12
 *   SCCB(I2C)  : SDA=GPIO13, SCL=GPIO14
 *   microSD SPI: CS=GPIO15, MOSI=GPIO16, MISO=GPIO17, CLK=GPIO18
 *   原生 USB   : D-=GPIO19, D+=GPIO20 （下载+日志，无需 CH340）
 *   按键 SW2   : GPIO21 （录像/开关机，内部上拉，按下接地）
 *   LED 状态灯 : GPIO48 低电平点亮（3V3->R2->D1阳极->D1阴极->GPIO48）
 *               开机快闪3下、录像时常亮、关机熄灭；见 README 硬件说明。
 *               V2 已把 LED 从 strapping 脚 GPIO45 移到 GPIO48，避免上电采样时
 *               外部 LED 电流把 VDD_SPI 误设为 1.8V 导致 Flash 掉电。
 *   充电灯 D3  : TP4057.CHRG 纯硬件驱动（VBUS->R7->D3->CHRG），充电时常亮，
 *               不占 GPIO、不受固件/深度睡眠影响，充满或拔电自动灭。
 *   EN/BOOT    : SW1 接模块 EN（pin45）带 RC，真正复位；SW3 接 GPIO0 仅下载用。
 *   摄像头控制 : PWDN=GPIO41, RESET=GPIO42（V2 已补进 24P FFC 线序）。
 */

#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
#include <string.h>
#include <stdbool.h>
#include <sys/stat.h>
#include <sys/unistd.h>
#include <dirent.h>
#include <time.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_system.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "nvs_flash.h"
#include "driver/gpio.h"
#include "driver/rtc_io.h"      /* v2 复审：rtc_gpio_pullup_en 深睡唤醒脚上拉 */
#include "driver/spi_master.h"
#include "esp_vfs_fat.h"
#include "sdmmc_cmd.h"
#include "esp_camera.h"

static const char *TAG = "minicam";

/* ---------------- 引脚定义（严格对应原理图） ---------------- */
#define PIN_CAM_D0   1
#define PIN_CAM_D1   2
#define PIN_CAM_D2   3
#define PIN_CAM_D3   4
#define PIN_CAM_D4   5
#define PIN_CAM_D5   6
#define PIN_CAM_D6   7
#define PIN_CAM_D7   8
#define PIN_CAM_XCLK 9
#define PIN_CAM_PCLK 10
#define PIN_CAM_VSYNC 11
#define PIN_CAM_HREF 12
#define PIN_CAM_SDA  13
#define PIN_CAM_SCL  14

#define PIN_SD_CS    15
#define PIN_SD_MOSI  16
#define PIN_SD_MISO  17
#define PIN_SD_CLK   18

#define PIN_BUTTON   21   /* SW2，内部上拉，按下为低 */
#define PIN_LED      48   /* 状态灯: GPIO48，低电平点亮(灌电流), 高电平熄灭 */
#define PIN_CAM_PWDN 41   /* 摄像头 PWDN，低=正常工作 */
#define PIN_CAM_RESET 42  /* 摄像头 RESET，高=正常工作 */

/* LED 状态灯控制：低电平点亮 */
#define LED_ON()   gpio_set_level(PIN_LED, 0)
#define LED_OFF()  gpio_set_level(PIN_LED, 1)

/* ---------------- 录像参数 ---------------- */
#define VIDEO_FPS       12                 /* VGA MJPEG 在 S3+PSRAM 下稳定可达 */
#define FRAME_DELAY_MS  (1000 / VIDEO_FPS)
#define MAX_FRAMES      200000             /* 约 4.6 小时 @12fps，足够电池续航 */
#define SD_MOUNT_POINT  "/sdcard"

/* ==================================================================
 * MJPEG-in-AVI 封装器：把连续 JPEG 帧写成标准 AVI，VLC/播放器可直接播放
 * ================================================================== */
typedef struct {
    FILE   *f;
    uint32_t width, height, fps;
    uint32_t frames;
    uint32_t *offsets;   /* 每帧相对 'movi' 数据区的偏移 */
    uint32_t *sizes;     /* 每帧 JPEG 字节数 */
    long    riff_size_pos;   /* RIFF 大小字段位置 */
    long    avih_frames_pos; /* avih.dwTotalFrames 位置 */
    long    strh_length_pos; /* strh.dwLength 位置 */
    long    movi_size_pos;   /* LIST movi 大小字段位置 */
    long    idx_pos;         /* idx1 写入起始位置 */
    long    avih_us_pos;     /* avih.dwMicroSecPerFrame，用于回填真实帧率 */
    long    strh_rate_pos;   /* strh.dwRate */
    int64_t first_us, last_us;  /* 实际取帧时间，避免写死 12fps 造成播放加速 */
    bool    failed;          /* 写卡失败标志，停止继续写坏文件 */
} avi_t;

static void le16(FILE *f, uint16_t v) { fputc(v & 0xff, f); fputc((v >> 8) & 0xff, f); }
static void le32(FILE *f, uint32_t v) {
    fputc(v & 0xff, f); fputc((v >> 8) & 0xff, f);
    fputc((v >> 16) & 0xff, f); fputc((v >> 24) & 0xff, f);
}
static void put_fourcc(FILE *f, const char *s) { fwrite(s, 1, 4, f); }
static void pad_even(FILE *f, uint32_t n) { if (n & 1) fputc(0, f); }

static bool avi_open(avi_t *a, const char *path, uint32_t w, uint32_t h, uint32_t fps) {
    memset(a, 0, sizeof(*a));
    a->width = w; a->height = h; a->fps = fps;
    a->offsets = heap_caps_malloc(MAX_FRAMES * sizeof(uint32_t), MALLOC_CAP_SPIRAM);
    a->sizes   = heap_caps_malloc(MAX_FRAMES * sizeof(uint32_t), MALLOC_CAP_SPIRAM);
    if (!a->offsets || !a->sizes) {
        ESP_LOGE(TAG, "AVI index alloc failed");
        return false;
    }
    a->f = fopen(path, "wb");
    if (!a->f) {
        ESP_LOGE(TAG, "fopen %s failed", path);
        /* 修复 v2 复审第8项：所有失败路径都要释放 1.6MB 索引，避免反复重试耗尽 PSRAM */
        heap_caps_free(a->offsets); a->offsets = NULL;
        heap_caps_free(a->sizes);   a->sizes   = NULL;
        return false;
    }

    /* RIFF 'AVI ' 占位 */
    put_fourcc(a->f, "RIFF");
    a->riff_size_pos = ftell(a->f); le32(a->f, 0);
    put_fourcc(a->f, "AVI ");

    /* ---- LIST hdrl ----
       hdrl 内容 = "hdrl"(4) + avih块(8+56) + LIST strl块(8 + strl内容)
       strl内容 = "strl"(4) + strh块(8+56) + strf块(8+40) = 116
       => hdrl size = 4 + 64 + (8+116) = 192 */
    put_fourcc(a->f, "LIST");
    le32(a->f, 192);
    put_fourcc(a->f, "hdrl");

    /* avih (56 bytes) */
    put_fourcc(a->f, "avih"); le32(a->f, 56);
    a->avih_us_pos = ftell(a->f);
    le32(a->f, 1000000 / fps);          /* dwMicroSecPerFrame */
    le32(a->f, w * h * 3 * fps / 4);    /* dwMaxBytesPerSec */
    le32(a->f, 0);                      /* dwPaddingGranularity */
    le32(a->f, 0x10);                   /* dwFlags = AVIF_HASINDEX */
    a->avih_frames_pos = ftell(a->f); le32(a->f, 0); /* dwTotalFrames */
    le32(a->f, 0);                      /* dwInitialFrames */
    le32(a->f, 1);                      /* dwStreams */
    le32(a->f, w * h * 3);              /* dwSuggestedBufferSize */
    le32(a->f, w);                      /* dwWidth */
    le32(a->f, h);                      /* dwHeight */
    for (int i = 0; i < 4; i++) le32(a->f, 0); /* reserved */

    /* LIST strl: 内容 = "strl"(4)+strh(8+56)+strf(8+40) = 116 */
    put_fourcc(a->f, "LIST"); le32(a->f, 116); put_fourcc(a->f, "strl");

    /* strh (56 bytes) */
    put_fourcc(a->f, "strh"); le32(a->f, 56);
    put_fourcc(a->f, "vids"); put_fourcc(a->f, "MJPG");
    le32(a->f, 0); le16(a->f, 0); le16(a->f, 0);
    le32(a->f, 0);                      /* dwInitialFrames */
    le32(a->f, 1);                      /* dwScale */
    a->strh_rate_pos = ftell(a->f);
    le32(a->f, fps);                    /* dwRate */
    le32(a->f, 0);                      /* dwStart */
    a->strh_length_pos = ftell(a->f); le32(a->f, 0); /* dwLength */
    le32(a->f, w * h * 3);              /* dwSuggestedBufferSize */
    le32(a->f, (uint32_t)-1);           /* dwQuality */
    le32(a->f, 0);                      /* dwSampleSize */
    le16(a->f, 0); le16(a->f, 0); le16(a->f, w); le16(a->f, h); /* rcFrame */

    /* strf: BITMAPINFOHEADER (40 bytes) */
    put_fourcc(a->f, "strf"); le32(a->f, 40);
    le32(a->f, 40);                     /* biSize */
    le32(a->f, w);                      /* biWidth */
    le32(a->f, h);                      /* biHeight */
    le16(a->f, 1);                      /* biPlanes */
    le16(a->f, 24);                     /* biBitCount */
    put_fourcc(a->f, "MJPG");           /* biCompression */
    le32(a->f, w * h * 3);              /* biSizeImage */
    le32(a->f, 0); le32(a->f, 0); le32(a->f, 0); le32(a->f, 0);

    /* ---- LIST movi ---- */
    put_fourcc(a->f, "LIST");
    a->movi_size_pos = ftell(a->f); le32(a->f, 0);
    put_fourcc(a->f, "movi");

    if (ferror(a->f)) {
        ESP_LOGE(TAG, "AVI 头写入失败，磁盘/卡可能已满");
        fclose(a->f); a->f = NULL;
        heap_caps_free(a->offsets); heap_caps_free(a->sizes);
        return false;
    }
    fflush(a->f);
    ESP_LOGI(TAG, "AVI 已创建: %s (%" PRIu32 "x%" PRIu32 " @%" PRIu32 "fps)", path, w, h, fps);
    return true;
}

/* 周期性把当前帧数/长度写回头部并 flush。
   真掉电时最多丢失最后 CHECKPOINT 帧的索引信息，文件仍可被播放器识别。 */
#define AVI_CHECKPOINT_FRAMES 120
static void avi_checkpoint(avi_t *a) {
    if (!a || !a->f || a->failed) return;
    long pos = ftell(a->f);
    if (pos < 0) { a->failed = true; return; }
    fseek(a->f, a->avih_frames_pos, SEEK_SET); le32(a->f, a->frames);
    fseek(a->f, a->strh_length_pos, SEEK_SET); le32(a->f, a->frames);
    fseek(a->f, a->movi_size_pos, SEEK_SET);
    le32(a->f, pos - (a->movi_size_pos + 4));
    /* 修复 v2 复审第1/4项：checkpoint 同时回填 RIFF 总长与真实平均帧率。
       掉电时 RIFF size 不再是 0，播放器兼容性大幅提升（idx1 仍只在正常关闭写，
       但多数播放器在无索引时可按 movi 顺序流式播放）。 */
    fseek(a->f, a->riff_size_pos, SEEK_SET); le32(a->f, pos - 8);
    if (a->frames > 1 && a->last_us > a->first_us) {
        uint32_t real_fps = (uint32_t)((int64_t)a->frames * 1000000 /
                                       (a->last_us - a->first_us));
        if (real_fps == 0) real_fps = 1;
        if (real_fps > 60) real_fps = 60;
        fseek(a->f, a->avih_us_pos, SEEK_SET); le32(a->f, 1000000 / real_fps);
        fseek(a->f, a->strh_rate_pos, SEEK_SET); le32(a->f, real_fps);
    }
    fseek(a->f, pos, SEEK_SET);
    if (fflush(a->f) != 0 || ferror(a->f)) {
        ESP_LOGE(TAG, "AVI checkpoint 写卡失败（卡满/拔卡？）");
        a->failed = true;
    }
}

static bool avi_add_frame(avi_t *a, const uint8_t *jpg, uint32_t len) {
    if (!a || !a->f || a->failed) return false;
    if (a->frames >= MAX_FRAMES) return false;
    long here = ftell(a->f);
    if (here < 0) { a->failed = true; return false; }
    /* 相对 movi 数据区起点 = movi_size_pos + 8 (size 之后紧跟 'movi') */
    long data_start = a->movi_size_pos + 8;
    a->offsets[a->frames] = (uint32_t)(here - data_start);
    a->sizes[a->frames] = len;
    put_fourcc(a->f, "00dc");
    le32(a->f, len);
    if (fwrite(jpg, 1, len, a->f) != len) {
        ESP_LOGE(TAG, "写 JPEG 帧失败（卡满或接触不良）");
        a->failed = true;
        return false;
    }
    pad_even(a->f, len);
    a->frames++;
    int64_t now = esp_timer_get_time();
    if (a->first_us == 0) a->first_us = now;
    a->last_us = now;
    if (a->frames % AVI_CHECKPOINT_FRAMES == 0) avi_checkpoint(a);
    return !a->failed;
}

static void avi_close(avi_t *a) {
    if (!a || !a->f) return;
    long pos;
    /* idx1 索引 */
    a->idx_pos = ftell(a->f);
    put_fourcc(a->f, "idx1");
    le32(a->f, a->frames * 16);
    for (uint32_t i = 0; i < a->frames; i++) {
        put_fourcc(a->f, "00dc");
        le32(a->f, 0x10);               /* AVIIF_KEYFRAME */
        le32(a->f, a->offsets[i]);
        le32(a->f, a->sizes[i]);
    }
    long file_end = ftell(a->f);

    /* 回填 RIFF 大小 = 文件长度 - 8 */
    pos = ftell(a->f); fseek(a->f, a->riff_size_pos, SEEK_SET); le32(a->f, file_end - 8);
    /* 回填总帧数 */
    fseek(a->f, a->avih_frames_pos, SEEK_SET); le32(a->f, a->frames);
    fseek(a->f, a->strh_length_pos, SEEK_SET); le32(a->f, a->frames);
    /* 回填真实平均帧率：实际取帧通常低于 12fps，写死会让视频播放加速 */
    if (a->frames > 1 && a->last_us > a->first_us) {
        uint32_t real_fps = (uint32_t)((int64_t)a->frames * 1000000 /
                                       (a->last_us - a->first_us));
        if (real_fps == 0) real_fps = 1;
        if (real_fps > 60) real_fps = 60;
        fseek(a->f, a->avih_us_pos, SEEK_SET); le32(a->f, 1000000 / real_fps);
        fseek(a->f, a->strh_rate_pos, SEEK_SET); le32(a->f, real_fps);
        ESP_LOGI(TAG, "实际平均帧率 %" PRIu32 " fps（已回填 AVI 头）", real_fps);
    }
    /* 回填 movi 大小 = idx1 起点 - (movi_size_pos + 4) */
    fseek(a->f, a->movi_size_pos, SEEK_SET); le32(a->f, a->idx_pos - (a->movi_size_pos + 4));
    fseek(a->f, pos, SEEK_SET);
    /* 修复 v2 复审第3项：关闭时的索引/头回填也要查写错误，失败要标记，不能假装保存成功 */
    if (fflush(a->f) != 0 || ferror(a->f)) {
        ESP_LOGE(TAG, "AVI 关闭回填失败，文件索引可能不完整");
        a->failed = true;
    }
    fclose(a->f);
    a->f = NULL;
    ESP_LOGI(TAG, "AVI 已保存，共 %" PRIu32 " 帧%s", a->frames,
             a->failed ? "（注意：写卡中途失败，文件可能不完整）" : "");
    if (a->offsets) heap_caps_free(a->offsets);
    if (a->sizes)   heap_caps_free(a->sizes);
}

/* ==================================================================
 * microSD 初始化（SPI2，引脚见定义）
 * ================================================================== */
static sdmmc_card_t *g_card = NULL;  /* 供卸载使用 */

static sdmmc_card_t *sd_init(void) {
    sdmmc_card_t *card = NULL;
    esp_vfs_fat_sdmmc_mount_config_t mount_cfg = {
        .format_if_mount_failed = false,
        .max_files = 3,
        .allocation_unit_size = 16 * 1024,
    };
    spi_bus_config_t bus_cfg = {
        .mosi_io_num = PIN_SD_MOSI,
        .miso_io_num = PIN_SD_MISO,
        .sclk_io_num = PIN_SD_CLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4000,
    };
    sdmmc_host_t host = SDSPI_HOST_DEFAULT();
    host.slot = SPI2_HOST;
    esp_err_t ret = spi_bus_initialize(host.slot, &bus_cfg, SDSPI_DEFAULT_DMA);
    if (ret != ESP_OK && ret != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "SPI bus init failed: %s", esp_err_to_name(ret));
        return NULL;
    }
    sdspi_device_config_t slot = SDSPI_DEVICE_CONFIG_DEFAULT();
    slot.gpio_cs = PIN_SD_CS;
    slot.host_id = host.slot;

    ret = esp_vfs_fat_sdspi_mount(SD_MOUNT_POINT, &host, &slot, &mount_cfg, &card);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "SD mount failed: %s（请确认已插 FAT32 格式 TF 卡）", esp_err_to_name(ret));
        return NULL;
    }
    sdmmc_card_print_info(stdout, card);
    g_card = card;
    return card;
}

/* ==================================================================
 * 摄像头初始化：OV2640, DVP, JPEG, PSRAM 帧缓冲
 * ================================================================== */
static bool camera_init(void) {
    camera_config_t cfg = {0};
    cfg.ledc_timer   = LEDC_TIMER_0;
    cfg.ledc_channel = LEDC_CHANNEL_0;
    cfg.pin_d0 = PIN_CAM_D0; cfg.pin_d1 = PIN_CAM_D1;
    cfg.pin_d2 = PIN_CAM_D2; cfg.pin_d3 = PIN_CAM_D3;
    cfg.pin_d4 = PIN_CAM_D4; cfg.pin_d5 = PIN_CAM_D5;
    cfg.pin_d6 = PIN_CAM_D6; cfg.pin_d7 = PIN_CAM_D7;
    cfg.pin_xclk = PIN_CAM_XCLK;
    cfg.pin_pclk = PIN_CAM_PCLK;
    cfg.pin_vsync = PIN_CAM_VSYNC;
    cfg.pin_href = PIN_CAM_HREF;
    cfg.pin_sccb_sda = PIN_CAM_SDA;
    cfg.pin_sccb_scl = PIN_CAM_SCL;
    cfg.pin_pwdn = PIN_CAM_PWDN;   /* V2: 24P FFC pin4，低电平正常工作 */
    cfg.pin_reset = PIN_CAM_RESET; /* V2: 24P FFC pin5，高电平正常工作 */
    cfg.xclk_freq_hz = 20000000;
    cfg.pixel_format = PIXFORMAT_JPEG;
    cfg.frame_size  = FRAMESIZE_VGA;   /* 640x480，兼顾清晰度/流畅度/电流 */
    cfg.jpeg_quality = 12;             /* 越小越清晰、文件越大 */
    cfg.fb_count = 2;
    cfg.fb_location = CAMERA_FB_IN_PSRAM; /* 关键：PSRAM 缓冲，防止卡顿 */
    cfg.grab_mode = CAMERA_GRAB_LATEST;

    esp_err_t err = esp_camera_init(&cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Camera init failed: %s", esp_err_to_name(err));
        return false;
    }
    /* 若有 OV2640，微调图像：镜像/亮度由默认即可，这里只打印传感器 ID */
    sensor_t *s = esp_camera_sensor_get();
    if (s) {
        ESP_LOGI(TAG, "Camera sensor ID=0x%02x, PID=0x%02x", s->id.PID >> 8, s->id.PID & 0xff);
    }
    return true;
}

/* ==================================================================
 * 按键：内部上拉，按下为低，软件防抖
 * ================================================================== */
static void button_init(void) {
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << PIN_BUTTON,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&io);
    /* 状态灯：推挽输出，默认高电平熄灭 */
    gpio_config_t led_io = {
        .pin_bit_mask = 1ULL << PIN_LED,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&led_io);
    LED_OFF();
}

/* 开机提示：快闪 3 下（每下亮 120ms 灭 120ms） */
static void led_boot_indicate(void) {
    for (int i = 0; i < 3; i++) {
        LED_ON();  vTaskDelay(pdMS_TO_TICKS(120));
        LED_OFF(); vTaskDelay(pdMS_TO_TICKS(120));
    }
}

/* 返回 true 表示检测到一次稳定的“按下”沿 */
static bool button_pressed(void) {
    if (gpio_get_level(PIN_BUTTON) != 0) return false;
    vTaskDelay(pdMS_TO_TICKS(30));
    if (gpio_get_level(PIN_BUTTON) != 0) return false;
    while (gpio_get_level(PIN_BUTTON) == 0) vTaskDelay(pdMS_TO_TICKS(20)); /* 等释放 */
    return true;
}

/* ==================================================================
 * 关机：关闭摄像头、卸载 SD、配置 GPIO21 唤醒、进入深度睡眠
 * ================================================================== */
static void power_off(void) {
    ESP_LOGI(TAG, "关机：进入深度睡眠，按 SW2 可再次开机录像");
    LED_OFF();   /* IO48 输出高，确保睡眠时 LED 不微亮漏电 */
    fflush(NULL);
    esp_camera_deinit();
    /* 修复 v2 复审第5项：驱动 deinit 不会置 PWDN，摄像头在深睡中持续耗电。
       先把 PWDN 拉高（掉电模式），再 hold，确保深睡期间摄像头关闭。 */
    gpio_set_level(PIN_CAM_PWDN, 1);
    gpio_hold_en(PIN_CAM_PWDN);
    esp_vfs_fat_sdcard_unmount(SD_MOUNT_POINT, g_card);
    spi_bus_free(SPI2_HOST);
    vTaskDelay(pdMS_TO_TICKS(100));
    /* 修复 v2 复审第5项：深睡后数字 pads 高阻，LED 可能微亮。
       先 hold LED 熄灭态，再让 RTC 接管，唤醒后 unhold。 */
    gpio_hold_en(PIN_LED);
    gpio_deep_sleep_hold_en();
    /* GPIO21 低电平唤醒（按键按下接地）。
       修复 v2 复审第11项：深睡中数字上拉失效，必须用 RTC 上拉，否则脚浮空会误唤醒/漏电。 */
    rtc_gpio_pullup_en(PIN_BUTTON);
    rtc_gpio_pulldown_dis(PIN_BUTTON);
    esp_sleep_enable_ext1_wakeup(1ULL << PIN_BUTTON, ESP_EXT1_WAKEUP_ANY_LOW);
    esp_deep_sleep_start();
}

/* ==================================================================
 * 主流程
 * ================================================================== */
/* 深度睡眠期间保留的录像序号（RTC 内存仅深度睡眠保留，真掉电会丢失） */
static RTC_NOINIT_ATTR int g_seq;

/* 从 SD 卡已有文件推算下一个录像序号，避免真掉电后 RTC 归 1 而覆盖旧录像 */
static int next_video_seq(void) {
    int max_seq = 0;
    DIR *dir = opendir(SD_MOUNT_POINT);
    if (dir) {
        struct dirent *ent;
        while ((ent = readdir(dir)) != NULL) {
            int seq = 0;
            if (sscanf(ent->d_name, "VID_%04d.AVI", &seq) == 1 && seq > max_seq) {
                max_seq = seq;
            }
        }
        closedir(dir);
    }
    if (max_seq >= 9999) {
        ESP_LOGE(TAG, "VID 序号已达上限 9999，请清理 SD 卡后再录");
        return 10000;
    }
    return max_seq + 1;
}

void app_main(void) {
    ESP_LOGI(TAG, "========================================");
    ESP_LOGI(TAG, " MiniCam 启动 (ESP32-S3-MINI-1-N4R2)");
    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    ESP_LOGI(TAG, " 唤醒原因: %d (2=GPIO按键)", cause);
    ESP_LOGI(TAG, "========================================");

    /* NVS 初始化（摄像头/电源管理组件需要） */
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }

    /* 修复 v2 复审第5项：深睡前 hold 了 LED/PWDN，唤醒后必须释放，否则引脚锁死无法控制 */
    gpio_deep_sleep_hold_dis();
    gpio_hold_dis(PIN_LED);
    gpio_hold_dis(PIN_CAM_PWDN);

    button_init();
    led_boot_indicate();   /* 开机提示：状态灯快闪 3 下 */
    ESP_LOGI(TAG, "开机提示完成（状态灯快闪3下）");

    /* 【v2 复审第2项·致命修复】必须先挂载 SD 卡，再扫描卡内文件序号！
       原代码在 sd_init() 之前调用 next_video_seq()，此时卡未挂载，opendir 必失败
       → 恒返回 1 → fopen "wb" 截断 VID_0001.AVI，真掉电后旧录像被覆盖。
       现把扫描移到挂载成功之后，彻底修复数据丢失。 */
    if (!sd_init()) {
        ESP_LOGE(TAG, "未检测到 SD 卡，无法录像。请插入 FAT32 卡后按 SW2 重启。");
        /* 修复 v2 复审第6项：SD 失败要慢闪提示，不再无灯空转 */
        for (int i = 0; i < 3; i++) {
            LED_ON();  vTaskDelay(pdMS_TO_TICKS(150));
            LED_OFF(); vTaskDelay(pdMS_TO_TICKS(150));
        }
        /* 无卡时等待按键，按下后重启重试 */
        while (1) {
            if (button_pressed()) esp_restart();
            vTaskDelay(pdMS_TO_TICKS(50));
        }
    }

    /* 卡已挂载，现在扫描才能读到真实文件序号 */
    int s_file_seq = next_video_seq();
    g_seq = s_file_seq;
    ESP_LOGI(TAG, "SD 卡已有录像最大序号 %d，本次将从 VID_%04d.AVI 开始",
             s_file_seq - 1, s_file_seq);

    if (!camera_init()) {
        ESP_LOGE(TAG, "摄像头初始化失败，请检查 24P FFC 排线方向/线序。");
        /* 错误提示：慢闪 5 次后进入深度睡眠，不再空转耗电 */
        for (int i = 0; i < 5; i++) {
            LED_ON();  vTaskDelay(pdMS_TO_TICKS(400));
            LED_OFF(); vTaskDelay(pdMS_TO_TICKS(400));
        }
        esp_sleep_enable_ext1_wakeup(1ULL << PIN_BUTTON, ESP_EXT1_WAKEUP_ANY_LOW);
        esp_deep_sleep_start();
    }

    /* 生成录像文件名：VID_0001.AVI 递增 */
    char path[64];
    snprintf(path, sizeof(path), "%s/VID_%04d.AVI", SD_MOUNT_POINT, s_file_seq);
    g_seq = s_file_seq + 1;

    avi_t avi;
    if (!avi_open(&avi, path, 640, 480, VIDEO_FPS)) {
        ESP_LOGE(TAG, "创建录像文件失败（卡满/只读/接触不良）");
        /* 修复 v2 复审第6项：原来死循环空转耗电，改为快闪 8 次后关机深度睡眠 */
        for (int i = 0; i < 8; i++) {
            LED_ON();  vTaskDelay(pdMS_TO_TICKS(120));
            LED_OFF(); vTaskDelay(pdMS_TO_TICKS(120));
        }
        power_off();
        return;
    }

    LED_ON();              /* 录像中：状态灯常亮 */
    ESP_LOGI(TAG, "开始录像：%s（状态灯常亮）", path);
    ESP_LOGI(TAG, "再按一次 SW2 停止并关机保存");

    /* 启动后给 800ms 宽限，避免关机时未松手导致误触发 */
    vTaskDelay(pdMS_TO_TICKS(800));

    bool recording = true;
    uint32_t frames = 0;
    while (recording) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (!fb) {
            ESP_LOGW(TAG, "取帧失败，重试");
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        if (fb->format != PIXFORMAT_JPEG) {
            ESP_LOGW(TAG, "非 JPEG 帧，跳过");
            esp_camera_fb_return(fb);
            continue;
        }
        if (!avi_add_frame(&avi, fb->buf, fb->len)) {
            if (avi.failed) {
                ESP_LOGW(TAG, "写卡失败，停止录像（文件保留已写入部分）");
            } else {
                ESP_LOGW(TAG, "达到最大帧数，停止");
            }
            esp_camera_fb_return(fb);
            break;
        }
        esp_camera_fb_return(fb);
        frames++;
        if (frames % (VIDEO_FPS * 10) == 0) {
            ESP_LOGI(TAG, "已录 %" PRIu32 " 帧 (~%" PRIu32 "s)", frames, frames / VIDEO_FPS);
        }
        /* 在帧间隙检测按键（非阻塞） */
        if (gpio_get_level(PIN_BUTTON) == 0) {
            vTaskDelay(pdMS_TO_TICKS(30));
            if (gpio_get_level(PIN_BUTTON) == 0) {
                while (gpio_get_level(PIN_BUTTON) == 0) vTaskDelay(pdMS_TO_TICKS(20));
                recording = false;
            }
        }
        vTaskDelay(pdMS_TO_TICKS(FRAME_DELAY_MS));
    }

    LED_OFF();             /* 停止录像：状态灯熄灭 */
    avi_close(&avi);
    ESP_LOGI(TAG, "录像结束，文件已保存并关闭（状态灯熄灭）。");
    power_off();   /* 关机（深度睡眠）；按键唤醒后从 app_main 重新执行 -> 再录一段 */
}
