/*
 * isp_hardware_glitch.c
 *
 * OMAP3 ISP Hardware-Authentic Glitch Simulator
 * Only implements real ISP pipeline failures
 *
 * Based on OMAP3 ISP pipeline stages:
 * - CCDC (Camera Controller & Data Converter)
 * - LSC (Lens Shading Correction)  
 * - CFA Interpolation
 * - Preview Engine (Color Correction, White Balance)
 * - Resizer
 * - H3A Statistics
 * - Black Level Clamping
 * - DMA Transfer Errors
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <time.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* Image buffer structure */
typedef struct {
    int width;
    int height;
    uint8_t *r, *g, *b;
} ImageBuffer;

/* ISP Hardware Glitch Parameters */
typedef struct {
    float intensity;                  // Overall glitch severity 0.0-1.0
    
    /* CCDC Failures */
    int enable_dead_pixels;          // Stuck sensor pixels
    int enable_hot_pixels;           // Overly bright pixels
    int enable_line_buffer_overflow; // Horizontal line corruption
    int enable_sync_error;           // Frame sync failures
    
    /* Bayer/CFA Failures */
    int enable_cfa_interpolation;    // Demosaicing errors
    int enable_bayer_pattern;        // Raw Bayer grid visible
    
    /* LSC Failures */
    int enable_lens_shading;         // Vignetting from failed correction
    
    /* Preview Engine Failures */
    int enable_white_balance;        // Color cast errors
    int enable_color_matrix;         // Hue shifts
    int enable_gamma_failure;        // Tone curve errors
    
    /* H3A Failures */
    int enable_ae_failure;           // Auto-exposure errors
    int enable_awb_failure;          // Auto white balance errors
    
    /* Memory/DMA Failures */
    int enable_dma_corruption;       // Transfer errors
    int enable_black_level;          // Black level offset errors
    
    /* Resizer Failures */
    int enable_scaling_artifacts;    // Scaling algorithm errors
    
    unsigned int seed;
} ISPGlitchParams;

/* Include ISP tables */
static const uint8_t gamma_table[] = {
#include "omap3isp/gamma_table.h"
};

static const int8_t cfa_coef[] = {
#include "omap3isp/cfa_coef_table.h"
};

/* Random number generator */
static uint32_t rand_state = 12345;

static inline uint32_t fast_rand(void) {
    rand_state = rand_state * 1103515245 + 12345;
    return (rand_state / 65536) % 32768;
}

static inline float fast_randf(void) {
    return (fast_rand() % 10000) / 10000.0f;
}

/* PPM I/O */
ImageBuffer* load_ppm(const char *filename) {
    FILE *f = fopen(filename, "rb");
    if (!f) {
        fprintf(stderr, "Error: Cannot open %s\n", filename);
        return NULL;
    }

    char magic[3];
    int width, height, maxval;
    fscanf(f, "%2s", magic);
    
    if (strcmp(magic, "P6") != 0) {
        fprintf(stderr, "Error: Only P6 PPM format supported\n");
        fclose(f);
        return NULL;
    }

    int c;
    while ((c = fgetc(f)) == '#') {
        while (fgetc(f) != '\n');
    }
    ungetc(c, f);

    fscanf(f, "%d %d %d", &width, &height, &maxval);
    fgetc(f);

    ImageBuffer *img = malloc(sizeof(ImageBuffer));
    img->width = width;
    img->height = height;
    img->r = malloc(width * height);
    img->g = malloc(width * height);
    img->b = malloc(width * height);

    for (int i = 0; i < width * height; i++) {
        img->r[i] = fgetc(f);
        img->g[i] = fgetc(f);
        img->b[i] = fgetc(f);
    }

    fclose(f);
    return img;
}

void save_ppm(const char *filename, ImageBuffer *img) {
    FILE *f = fopen(filename, "wb");
    if (!f) return;

    fprintf(f, "P6\n%d %d\n255\n", img->width, img->height);
    for (int i = 0; i < img->width * img->height; i++) {
        fputc(img->r[i], f);
        fputc(img->g[i], f);
        fputc(img->b[i], f);
    }
    fclose(f);
}

void free_image(ImageBuffer *img) {
    if (img) {
        free(img->r);
        free(img->g);
        free(img->b);
        free(img);
    }
}

/* ========== CCDC FAILURES ========== */

/* Dead pixels - stuck at black */
void glitch_dead_pixels(ImageBuffer *img, float intensity) {
    int num_dead = (int)(img->width * img->height * intensity * 0.001f);
    
    for (int i = 0; i < num_dead; i++) {
        int idx = fast_rand() % (img->width * img->height);
        img->r[idx] = 0;
        img->g[idx] = 0;
        img->b[idx] = 0;
    }
}

/* Hot pixels - stuck at bright */
void glitch_hot_pixels(ImageBuffer *img, float intensity) {
    int num_hot = (int)(img->width * img->height * intensity * 0.001f);
    
    for (int i = 0; i < num_hot; i++) {
        int idx = fast_rand() % (img->width * img->height);
        img->r[idx] = 255;
        img->g[idx] = 255;
        img->b[idx] = 255;
    }
}

/* Line buffer overflow - entire horizontal lines corrupted */
void glitch_line_buffer_overflow(ImageBuffer *img, float intensity) {
    int num_lines = (int)(img->height * intensity * 0.05f);
    
    for (int i = 0; i < num_lines; i++) {
        int y = fast_rand() % img->height;
        int corruption_type = fast_rand() % 3;
        
        for (int x = 0; x < img->width; x++) {
            int idx = y * img->width + x;
            
            switch (corruption_type) {
                case 0: /* Repeat previous line */
                    if (y > 0) {
                        int prev_idx = (y - 1) * img->width + x;
                        img->r[idx] = img->r[prev_idx];
                        img->g[idx] = img->g[prev_idx];
                        img->b[idx] = img->b[prev_idx];
                    }
                    break;
                case 1: /* Zero out line */
                    img->r[idx] = 0;
                    img->g[idx] = 0;
                    img->b[idx] = 0;
                    break;
                case 2: /* Random noise */
                    img->r[idx] = fast_rand() % 256;
                    img->g[idx] = fast_rand() % 256;
                    img->b[idx] = fast_rand() % 256;
                    break;
            }
        }
    }
}

/* Frame sync error - partial frame shift */
void glitch_sync_error(ImageBuffer *img, float intensity) {
    if (fast_randf() > intensity * 0.3f) return;
    
    int shift_line = img->height / 2 + (fast_rand() % (img->height / 4));
    int shift_amount = (fast_rand() % (int)(img->width * 0.1f));
    
    for (int y = shift_line; y < img->height; y++) {
        uint8_t *temp_r = malloc(img->width);
        uint8_t *temp_g = malloc(img->width);
        uint8_t *temp_b = malloc(img->width);
        
        for (int x = 0; x < img->width; x++) {
            int src_x = (x + shift_amount) % img->width;
            int idx = y * img->width + x;
            int src_idx = y * img->width + src_x;
            temp_r[x] = img->r[src_idx];
            temp_g[x] = img->g[src_idx];
            temp_b[x] = img->b[src_idx];
        }
        
        for (int x = 0; x < img->width; x++) {
            int idx = y * img->width + x;
            img->r[idx] = temp_r[x];
            img->g[idx] = temp_g[x];
            img->b[idx] = temp_b[x];
        }
        
        free(temp_r);
        free(temp_g);
        free(temp_b);
    }
}

/* ========== BAYER/CFA FAILURES ========== */

/* CFA interpolation error - demosaicing artifacts */
void glitch_cfa_interpolation(ImageBuffer *img, float intensity) {
    int w = img->width;
    int h = img->height;
    
    int num_regions = (int)(w * h * intensity * 0.0001f);
    
    for (int i = 0; i < num_regions; i++) {
        int cx = fast_rand() % w;
        int cy = fast_rand() % h;
        int radius = 5 + fast_rand() % 20;
        
        for (int dy = -radius; dy <= radius; dy++) {
            for (int dx = -radius; dx <= radius; dx++) {
                int x = cx + dx;
                int y = cy + dy;
                
                if (x >= 0 && x < w && y >= 0 && y < h) {
                    int idx = y * w + x;
                    
                    /* Apply wrong CFA coefficient */
                    int coef_idx = ((x % 16) * 24 + (y % 16)) % 384;
                    int coef = cfa_coef[coef_idx];
                    
                    int r = img->r[idx] + coef;
                    int g = img->g[idx] - coef / 2;
                    int b = img->b[idx] + coef;
                    
                    img->r[idx] = r < 0 ? 0 : (r > 255 ? 255 : r);
                    img->g[idx] = g < 0 ? 0 : (g > 255 ? 255 : g);
                    img->b[idx] = b < 0 ? 0 : (b > 255 ? 255 : b);
                }
            }
        }
    }
}

/* Bayer pattern visible - as if RGB not properly interpolated */
void glitch_bayer_pattern(ImageBuffer *img, float intensity) {
    int w = img->width;
    int h = img->height;
    
    for (int y = 0; y < h; y += 2) {
        for (int x = 0; x < w; x += 2) {
            if (fast_randf() > intensity * 0.3f) continue;
            
            int idx_rg = y * w + x;
            int idx_gb = y * w + x + 1;
            int idx_gr = (y + 1) * w + x;
            int idx_bg = (y + 1) * w + x + 1;
            
            if (y + 1 < h && x + 1 < w) {
                /* RGGB Bayer pattern - kill channels */
                img->g[idx_rg] = img->r[idx_rg] / 2;  /* R pixel */
                img->b[idx_rg] = img->r[idx_rg] / 2;
                
                img->r[idx_gb] = img->g[idx_gb] / 2;  /* Gr pixel */
                img->b[idx_gb] = img->g[idx_gb] / 2;
                
                img->r[idx_gr] = img->g[idx_gr] / 2;  /* Gb pixel */
                img->b[idx_gr] = img->g[idx_gr] / 2;
                
                img->r[idx_bg] = img->b[idx_bg] / 2;  /* B pixel */
                img->g[idx_bg] = img->b[idx_bg] / 2;
            }
        }
    }
}

/* ========== LSC FAILURES ========== */

/* Lens shading correction failure - vignetting */
void glitch_lens_shading(ImageBuffer *img, float intensity) {
    int w = img->width;
    int h = img->height;
    float cx = w / 2.0f;
    float cy = h / 2.0f;
    float max_dist = sqrtf(cx * cx + cy * cy);
    
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            float dx = x - cx;
            float dy = y - cy;
            float dist = sqrtf(dx * dx + dy * dy);
            float falloff = 1.0f - (dist / max_dist) * intensity;
            
            int idx = y * w + x;
            img->r[idx] = (uint8_t)(img->r[idx] * falloff);
            img->g[idx] = (uint8_t)(img->g[idx] * falloff);
            img->b[idx] = (uint8_t)(img->b[idx] * falloff);
        }
    }
}

/* ========== PREVIEW ENGINE FAILURES ========== */

/* White balance failure - color cast */
void glitch_white_balance(ImageBuffer *img, float intensity) {
    float r_gain = 1.0f + (fast_randf() - 0.5f) * intensity;
    float g_gain = 1.0f + (fast_randf() - 0.5f) * intensity * 0.5f;
    float b_gain = 1.0f + (fast_randf() - 0.5f) * intensity;
    
    for (int i = 0; i < img->width * img->height; i++) {
        int r = (int)(img->r[i] * r_gain);
        int g = (int)(img->g[i] * g_gain);
        int b = (int)(img->b[i] * b_gain);
        
        img->r[i] = r < 0 ? 0 : (r > 255 ? 255 : r);
        img->g[i] = g < 0 ? 0 : (g > 255 ? 255 : g);
        img->b[i] = b < 0 ? 0 : (b > 255 ? 255 : b);
    }
}

/* Color matrix corruption - hue shifts */
void glitch_color_matrix(ImageBuffer *img, float intensity) {
    for (int i = 0; i < img->width * img->height; i++) {
        if (fast_randf() < intensity * 0.1f) {
            uint8_t orig_r = img->r[i];
            uint8_t orig_g = img->g[i];
            uint8_t orig_b = img->b[i];
            
            /* Apply wrong color matrix */
            img->r[i] = (orig_r * 0.7f + orig_g * 0.3f);
            img->g[i] = (orig_g * 0.6f + orig_b * 0.4f);
            img->b[i] = (orig_b * 0.7f + orig_r * 0.3f);
        }
    }
}

/* Gamma failure - wrong tone curve */
void glitch_gamma_failure(ImageBuffer *img, float intensity) {
    if (fast_randf() > intensity) return;
    
    /* Apply inverted or corrupted gamma */
    for (int i = 0; i < img->width * img->height; i++) {
        img->r[i] = 255 - gamma_table[255 - img->r[i]];
        img->g[i] = 255 - gamma_table[255 - img->g[i]];
        img->b[i] = 255 - gamma_table[255 - img->b[i]];
    }
}

/* ========== H3A FAILURES ========== */

/* Auto-exposure failure - over/underexposure */
void glitch_ae_failure(ImageBuffer *img, float intensity) {
    float exposure = (fast_randf() < 0.5f) ? (1.0f + intensity) : (1.0f - intensity * 0.8f);
    
    for (int i = 0; i < img->width * img->height; i++) {
        int r = (int)(img->r[i] * exposure);
        int g = (int)(img->g[i] * exposure);
        int b = (int)(img->b[i] * exposure);
        
        img->r[i] = r < 0 ? 0 : (r > 255 ? 255 : r);
        img->g[i] = g < 0 ? 0 : (g > 255 ? 255 : g);
        img->b[i] = b < 0 ? 0 : (b > 255 ? 255 : b);
    }
}

/* ========== DMA FAILURES ========== */

/* DMA corruption - blocky artifacts */
void glitch_dma_corruption(ImageBuffer *img, float intensity) {
    int num_blocks = (int)(img->width * img->height * intensity * 0.00001f);
    
    for (int i = 0; i < num_blocks; i++) {
        int bx = fast_rand() % (img->width - 32);
        int by = fast_rand() % (img->height - 32);
        int bw = 8 + fast_rand() % 24;
        int bh = 8 + fast_rand() % 24;
        
        uint8_t val_r = fast_rand() % 256;
        uint8_t val_g = fast_rand() % 256;
        uint8_t val_b = fast_rand() % 256;
        
        for (int y = by; y < by + bh && y < img->height; y++) {
            for (int x = bx; x < bx + bw && x < img->width; x++) {
                int idx = y * img->width + x;
                img->r[idx] = val_r;
                img->g[idx] = val_g;
                img->b[idx] = val_b;
            }
        }
    }
}

/* Black level clamping error */
void glitch_black_level(ImageBuffer *img, float intensity) {
    int black_offset = (int)((fast_randf() - 0.5f) * intensity * 100);
    
    for (int i = 0; i < img->width * img->height; i++) {
        int r = img->r[i] + black_offset;
        int g = img->g[i] + black_offset;
        int b = img->b[i] + black_offset;
        
        img->r[i] = r < 0 ? 0 : (r > 255 ? 255 : r);
        img->g[i] = g < 0 ? 0 : (g > 255 ? 255 : g);
        img->b[i] = b < 0 ? 0 : (b > 255 ? 255 : b);
    }
}

/* ========== RESIZER FAILURES ========== */

/* Scaling artifacts - blocky/aliased */
void glitch_scaling_artifacts(ImageBuffer *img, float intensity) {
    /* Simulate bad bilinear interpolation */
    int block_size = 2 + (int)(intensity * 8);
    
    for (int y = 0; y < img->height; y += block_size) {
        for (int x = 0; x < img->width; x += block_size) {
            if (fast_randf() < intensity * 0.2f) {
                int idx = y * img->width + x;
                uint8_t avg_r = img->r[idx];
                uint8_t avg_g = img->g[idx];
                uint8_t avg_b = img->b[idx];
                
                for (int dy = 0; dy < block_size && y + dy < img->height; dy++) {
                    for (int dx = 0; dx < block_size && x + dx < img->width; dx++) {
                        int block_idx = (y + dy) * img->width + (x + dx);
                        img->r[block_idx] = avg_r;
                        img->g[block_idx] = avg_g;
                        img->b[block_idx] = avg_b;
                    }
                }
            }
        }
    }
}

/* Main ISP glitch pipeline */
void process_isp_glitches(ImageBuffer *img, ISPGlitchParams *params) {
    printf("Processing OMAP3 ISP hardware glitches (intensity: %.2f)\n", params->intensity);
    
    rand_state = params->seed;
    
    if (params->enable_dead_pixels) {
        printf("  [CCDC] Dead pixels...\n");
        glitch_dead_pixels(img, params->intensity);
    }
    
    if (params->enable_hot_pixels) {
        printf("  [CCDC] Hot pixels...\n");
        glitch_hot_pixels(img, params->intensity);
    }
    
    if (params->enable_line_buffer_overflow) {
        printf("  [CCDC] Line buffer overflow...\n");
        glitch_line_buffer_overflow(img, params->intensity);
    }
    
    if (params->enable_sync_error) {
        printf("  [CCDC] Sync error...\n");
        glitch_sync_error(img, params->intensity);
    }
    
    if (params->enable_cfa_interpolation) {
        printf("  [CFA] Interpolation errors...\n");
        glitch_cfa_interpolation(img, params->intensity);
    }
    
    if (params->enable_bayer_pattern) {
        printf("  [CFA] Bayer pattern visible...\n");
        glitch_bayer_pattern(img, params->intensity);
    }
    
    if (params->enable_lens_shading) {
        printf("  [LSC] Lens shading failure...\n");
        glitch_lens_shading(img, params->intensity);
    }
    
    if (params->enable_white_balance) {
        printf("  [Preview] White balance failure...\n");
        glitch_white_balance(img, params->intensity);
    }
    
    if (params->enable_color_matrix) {
        printf("  [Preview] Color matrix corruption...\n");
        glitch_color_matrix(img, params->intensity);
    }
    
    if (params->enable_gamma_failure) {
        printf("  [Preview] Gamma failure...\n");
        glitch_gamma_failure(img, params->intensity);
    }
    
    if (params->enable_ae_failure) {
        printf("  [H3A] Auto-exposure failure...\n");
        glitch_ae_failure(img, params->intensity);
    }
    
    if (params->enable_dma_corruption) {
        printf("  [DMA] Transfer corruption...\n");
        glitch_dma_corruption(img, params->intensity);
    }
    
    if (params->enable_black_level) {
        printf("  [Preview] Black level error...\n");
        glitch_black_level(img, params->intensity);
    }
    
    if (params->enable_scaling_artifacts) {
        printf("  [Resizer] Scaling artifacts...\n");
        glitch_scaling_artifacts(img, params->intensity);
    }
    
    printf("ISP glitch processing complete!\n");
}

void print_usage(const char *prog) {
    printf("OMAP3 ISP Hardware-Authentic Glitch Simulator\n\n");
    printf("Usage: %s [options] <input.ppm> <output.ppm>\n\n", prog);
    printf("ISP Hardware Glitch Options:\n");
    printf("  -i, --intensity <0.0-1.0>    Overall glitch intensity (default: 0.5)\n\n");
    printf("  --dead-pixels                CCDC: Stuck dead pixels\n");
    printf("  --hot-pixels                 CCDC: Stuck bright pixels\n");
    printf("  --line-buffer                CCDC: Line buffer overflow\n");
    printf("  --sync-error                 CCDC: Frame sync errors\n");
    printf("  --cfa                        CFA: Demosaicing errors\n");
    printf("  --bayer                      CFA: Visible Bayer pattern\n");
    printf("  --lens-shading               LSC: Vignetting from failed correction\n");
    printf("  --white-balance              Preview: WB failure (color cast)\n");
    printf("  --color-matrix               Preview: Color matrix corruption\n");
    printf("  --gamma                      Preview: Gamma failure\n");
    printf("  --auto-exposure              H3A: AE failure\n");
    printf("  --dma                        DMA: Transfer corruption\n");
    printf("  --black-level                Preview: Black level errors\n");
    printf("  --scaling                    Resizer: Scaling artifacts\n");
    printf("  --all                        Enable all ISP glitches\n");
    printf("  -s, --seed <N>               Random seed (default: time-based)\n");
    printf("  -h, --help                   Show this help\n\n");
    printf("Example:\n");
    printf("  %s -i 0.7 --all input.ppm output.ppm\n\n", prog);
}

int main(int argc, char **argv) {
    if (argc < 3) {
        print_usage(argv[0]);
        return 1;
    }
    
    ISPGlitchParams params = {
        .intensity = 0.5f,
        .enable_dead_pixels = 0,
        .enable_hot_pixels = 0,
        .enable_line_buffer_overflow = 0,
        .enable_sync_error = 0,
        .enable_cfa_interpolation = 0,
        .enable_bayer_pattern = 0,
        .enable_lens_shading = 0,
        .enable_white_balance = 0,
        .enable_color_matrix = 0,
        .enable_gamma_failure = 0,
        .enable_ae_failure = 0,
        .enable_awb_failure = 0,
        .enable_dma_corruption = 0,
        .enable_black_level = 0,
        .enable_scaling_artifacts = 0,
        .seed = (unsigned int)time(NULL)
    };
    
    const char *input_file = NULL;
    const char *output_file = NULL;
    
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-i") == 0 || strcmp(argv[i], "--intensity") == 0) {
            if (i + 1 < argc) params.intensity = atof(argv[++i]);
        } else if (strcmp(argv[i], "--dead-pixels") == 0) {
            params.enable_dead_pixels = 1;
        } else if (strcmp(argv[i], "--hot-pixels") == 0) {
            params.enable_hot_pixels = 1;
        } else if (strcmp(argv[i], "--line-buffer") == 0) {
            params.enable_line_buffer_overflow = 1;
        } else if (strcmp(argv[i], "--sync-error") == 0) {
            params.enable_sync_error = 1;
        } else if (strcmp(argv[i], "--cfa") == 0) {
            params.enable_cfa_interpolation = 1;
        } else if (strcmp(argv[i], "--bayer") == 0) {
            params.enable_bayer_pattern = 1;
        } else if (strcmp(argv[i], "--lens-shading") == 0) {
            params.enable_lens_shading = 1;
        } else if (strcmp(argv[i], "--white-balance") == 0) {
            params.enable_white_balance = 1;
        } else if (strcmp(argv[i], "--color-matrix") == 0) {
            params.enable_color_matrix = 1;
        } else if (strcmp(argv[i], "--gamma") == 0) {
            params.enable_gamma_failure = 1;
        } else if (strcmp(argv[i], "--auto-exposure") == 0) {
            params.enable_ae_failure = 1;
        } else if (strcmp(argv[i], "--dma") == 0) {
            params.enable_dma_corruption = 1;
        } else if (strcmp(argv[i], "--black-level") == 0) {
            params.enable_black_level = 1;
        } else if (strcmp(argv[i], "--scaling") == 0) {
            params.enable_scaling_artifacts = 1;
        } else if (strcmp(argv[i], "--all") == 0) {
            params.enable_dead_pixels = 1;
            params.enable_hot_pixels = 1;
            params.enable_line_buffer_overflow = 1;
            params.enable_sync_error = 1;
            params.enable_cfa_interpolation = 1;
            params.enable_bayer_pattern = 1;
            params.enable_lens_shading = 1;
            params.enable_white_balance = 1;
            params.enable_color_matrix = 1;
            params.enable_gamma_failure = 1;
            params.enable_ae_failure = 1;
            params.enable_dma_corruption = 1;
            params.enable_black_level = 1;
            params.enable_scaling_artifacts = 1;
        } else if (strcmp(argv[i], "-s") == 0 || strcmp(argv[i], "--seed") == 0) {
            if (i + 1 < argc) params.seed = (unsigned int)atoi(argv[++i]);
        } else if (strcmp(argv[i], "-h") == 0 || strcmp(argv[i], "--help") == 0) {
            print_usage(argv[0]);
            return 0;
        } else if (input_file == NULL) {
            input_file = argv[i];
        } else if (output_file == NULL) {
            output_file = argv[i];
        }
    }
    
    if (!input_file || !output_file) {
        fprintf(stderr, "Error: Input and output files required\n");
        print_usage(argv[0]);
        return 1;
    }
    
    printf("=== OMAP3 ISP Hardware Glitch Simulator ===\n");
    printf("Input:  %s\n", input_file);
    printf("Output: %s\n\n", output_file);
    
    ImageBuffer *img = load_ppm(input_file);
    if (!img) return 1;
    
    process_isp_glitches(img, &params);
    
    save_ppm(output_file, img);
    printf("\nSaved: %s\n", output_file);
    
    free_image(img);
    return 0;
}
