/*
 * isp_glitch_simulator.c
 *
 * OMAP3 ISP Simulator with Gear360 Equirectangular Glitch Effects
 *
 * This simulator emulates the OMAP3 ISP pipeline used in Samsung Gear360
 * and applies controllable glitch effects suitable for 360-degree equirectangular images.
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

/* ISP pipeline configuration */
typedef struct {
    int width;
    int height;
    uint8_t *r, *g, *b;
} ImageBuffer;

/* Glitch parameters */
typedef struct {
    float intensity;           // 0.0 - 1.0
    int enable_chromatic_shift;
    int enable_sensor_noise;
    int enable_equirect_wrap;
    int enable_latitude_bands;
    int enable_pole_distort;
    unsigned int seed;
} GlitchParams;

/* Include ISP coefficient tables */
static const uint8_t gamma_table[] = {
#include "omap3isp/gamma_table.h"
};

static const uint8_t noise_filter[] = {
#include "omap3isp/noise_filter_table.h"
};

static const int8_t cfa_coef[] = {
#include "omap3isp/cfa_coef_table.h"
};

/* Fast pseudo-random number generator */
static uint32_t rand_state = 12345;

static inline uint32_t fast_rand(void) {
    rand_state = rand_state * 1103515245 + 12345;
    return (rand_state / 65536) % 32768;
}

static inline float fast_randf(void) {
    return (fast_rand() % 10000) / 10000.0f;
}

/* Image I/O - PPM format */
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

    /* Skip comments */
    int c;
    while ((c = fgetc(f)) == '#') {
        while (fgetc(f) != '\n');
    }
    ungetc(c, f);

    fscanf(f, "%d %d %d", &width, &height, &maxval);
    fgetc(f); /* newline */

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
    printf("Loaded %dx%d image from %s\n", width, height, filename);
    return img;
}

void save_ppm(const char *filename, ImageBuffer *img) {
    FILE *f = fopen(filename, "wb");
    if (!f) {
        fprintf(stderr, "Error: Cannot write %s\n", filename);
        return;
    }

    fprintf(f, "P6\n%d %d\n255\n", img->width, img->height);
    for (int i = 0; i < img->width * img->height; i++) {
        fputc(img->r[i], f);
        fputc(img->g[i], f);
        fputc(img->b[i], f);
    }

    fclose(f);
    printf("Saved glitched image to %s\n", filename);
}

void free_image(ImageBuffer *img) {
    if (img) {
        free(img->r);
        free(img->g);
        free(img->b);
        free(img);
    }
}

/* ISP Pipeline Stage 1: Gamma Correction */
void apply_gamma(ImageBuffer *img) {
    int size = img->width * img->height;
    for (int i = 0; i < size; i++) {
        img->r[i] = gamma_table[img->r[i]];
        img->g[i] = gamma_table[img->g[i]];
        img->b[i] = gamma_table[img->b[i]];
    }
}

/* ISP Pipeline Stage 2: Noise Filter (with glitch enhancement) */
void apply_noise_filter(ImageBuffer *img, float glitch_intensity) {
    int w = img->width;
    int h = img->height;
    
    for (int y = 1; y < h - 1; y++) {
        for (int x = 1; x < w - 1; x++) {
            int idx = y * w + x;
            
            /* Apply noise filter with glitch modulation */
            int nf_idx = ((x + y) % 64);
            float nf = noise_filter[nf_idx] / 255.0f;
            
            /* Add glitch-induced noise */
            if (fast_randf() < glitch_intensity * 0.1f) {
                int offset = (fast_rand() % 5) - 2;
                int neighbor = idx + offset;
                if (neighbor >= 0 && neighbor < w * h) {
                    img->r[idx] = (img->r[idx] + img->r[neighbor] * nf) / 2;
                    img->g[idx] = (img->g[idx] + img->g[neighbor] * nf) / 2;
                    img->b[idx] = (img->b[idx] + img->b[neighbor] * nf) / 2;
                }
            }
        }
    }
}

/* ISP Pipeline Stage 3: Color Filter Array with Glitch */
void apply_cfa_glitch(ImageBuffer *img, float glitch_intensity) {
    int w = img->width;
    int h = img->height;
    
    for (int y = 2; y < h - 2; y++) {
        for (int x = 2; x < w - 2; x++) {
            int idx = y * w + x;
            
            if (fast_randf() < glitch_intensity * 0.05f) {
                /* Apply CFA coefficient-based glitch */
                int cfa_idx = ((x * 13 + y * 7) % 384);
                int coef = cfa_coef[cfa_idx];
                
                int r = img->r[idx] + (coef * glitch_intensity) / 2;
                int g = img->g[idx] + (coef * glitch_intensity) / 2;
                int b = img->b[idx] + (coef * glitch_intensity) / 2;
                
                img->r[idx] = r < 0 ? 0 : (r > 255 ? 255 : r);
                img->g[idx] = g < 0 ? 0 : (g > 255 ? 255 : g);
                img->b[idx] = b < 0 ? 0 : (b > 255 ? 255 : b);
            }
        }
    }
}

/* Equirectangular geometry utilities */
static inline void pixel_to_latlon(int x, int y, int width, int height, 
                                   float *lat, float *lon) {
    *lon = (x / (float)width) * 2.0f * M_PI;
    *lat = (y / (float)height) * M_PI - M_PI / 2.0f;
}

static inline int is_near_pole(int y, int height) {
    float threshold = 0.15f; /* 15% from top/bottom */
    return (y < height * threshold) || (y > height * (1.0f - threshold));
}

/* Glitch Effect 1: Chromatic Shift (equirectangular-aware) */
void glitch_chromatic_shift(ImageBuffer *img, GlitchParams *params) {
    int w = img->width;
    int h = img->height;
    uint8_t *temp_r = malloc(w * h);
    uint8_t *temp_b = malloc(w * h);
    
    memcpy(temp_r, img->r, w * h);
    memcpy(temp_b, img->b, w * h);
    
    int shift = (int)(params->intensity * 20.0f) + 2;
    
    for (int y = 0; y < h; y++) {
        float lat, lon;
        pixel_to_latlon(w / 2, y, w, h, &lat, &lon);
        
        /* Latitude-dependent shift (stronger near equator) */
        float lat_factor = cos(lat) * params->intensity;
        int local_shift = (int)(shift * lat_factor);
        
        for (int x = 0; x < w; x++) {
            int idx = y * w + x;
            
            /* Wrap horizontally for equirectangular */
            int x_r = (x + local_shift) % w;
            int x_b = (x - local_shift + w) % w;
            
            img->r[idx] = temp_r[y * w + x_r];
            img->b[idx] = temp_b[y * w + x_b];
        }
    }
    
    free(temp_r);
    free(temp_b);
}

/* Glitch Effect 2: Sensor Noise Bands */
void glitch_sensor_noise(ImageBuffer *img, GlitchParams *params) {
    int size = img->width * img->height;
    int noise_level = (int)(params->intensity * 50.0f);
    
    for (int i = 0; i < size; i++) {
        if (fast_rand() % 100 < params->intensity * 20) {
            int noise = (fast_rand() % (noise_level * 2)) - noise_level;
            int r = img->r[i] + noise;
            int g = img->g[i] + noise;
            int b = img->b[i] + noise;
            
            img->r[i] = r < 0 ? 0 : (r > 255 ? 255 : r);
            img->g[i] = g < 0 ? 0 : (g > 255 ? 255 : g);
            img->b[i] = b < 0 ? 0 : (b > 255 ? 255 : b);
        }
    }
}

/* Glitch Effect 3: Horizontal Latitude Bands (360-specific) */
void glitch_latitude_bands(ImageBuffer *img, GlitchParams *params) {
    int w = img->width;
    int h = img->height;
    
    int num_bands = 3 + (int)(params->intensity * 10);
    
    for (int band = 0; band < num_bands; band++) {
        if (fast_randf() > params->intensity) continue;
        
        int band_y = fast_rand() % h;
        int band_height = 1 + fast_rand() % 10;
        int shift_amount = (fast_rand() % (int)(w * params->intensity * 0.3f));
        
        for (int dy = 0; dy < band_height && (band_y + dy) < h; dy++) {
            int y = band_y + dy;
            uint8_t *row_r = malloc(w);
            uint8_t *row_g = malloc(w);
            uint8_t *row_b = malloc(w);
            
            /* Copy and shift with wrapping */
            for (int x = 0; x < w; x++) {
                int src_x = (x + shift_amount) % w;
                int src_idx = y * w + src_x;
                row_r[x] = img->r[src_idx];
                row_g[x] = img->g[src_idx];
                row_b[x] = img->b[src_idx];
            }
            
            /* Write back */
            for (int x = 0; x < w; x++) {
                int idx = y * w + x;
                img->r[idx] = row_r[x];
                img->g[idx] = row_g[x];
                img->b[idx] = row_b[x];
            }
            
            free(row_r);
            free(row_g);
            free(row_b);
        }
    }
}

/* Glitch Effect 4: Pole Distortion (unique to 360) */
void glitch_pole_distortion(ImageBuffer *img, GlitchParams *params) {
    int w = img->width;
    int h = img->height;
    
    /* Top and bottom pole regions */
    int pole_height = (int)(h * 0.2f * params->intensity);
    
    for (int y = 0; y < pole_height; y++) {
        for (int x = 0; x < w; x++) {
            int idx = y * w + x;
            
            /* Top pole swirl */
            float angle = (x / (float)w) * 2.0f * M_PI;
            float radius = y / (float)pole_height;
            int swirl = (int)(sin(angle * 5.0f + radius * 10.0f) * w * 0.1f * params->intensity);
            int src_x = (x + swirl + w) % w;
            int src_idx = y * w + src_x;
            
            if (fast_randf() < params->intensity * 0.3f) {
                img->r[idx] = img->r[src_idx];
                img->g[idx] = img->g[src_idx];
                img->b[idx] = img->b[src_idx];
            }
        }
    }
    
    /* Bottom pole */
    for (int y = h - pole_height; y < h; y++) {
        for (int x = 0; x < w; x++) {
            int idx = y * w + x;
            
            float angle = (x / (float)w) * 2.0f * M_PI;
            float radius = (h - y) / (float)pole_height;
            int swirl = (int)(sin(angle * 5.0f + radius * 10.0f) * w * 0.1f * params->intensity);
            int src_x = (x - swirl + w) % w;
            int src_idx = y * w + src_x;
            
            if (fast_randf() < params->intensity * 0.3f) {
                img->r[idx] = img->r[src_idx];
                img->g[idx] = img->g[src_idx];
                img->b[idx] = img->b[src_idx];
            }
        }
    }
}

/* Glitch Effect 5: Vertical Edge Wrap Artifacts */
void glitch_edge_wrap(ImageBuffer *img, GlitchParams *params) {
    int w = img->width;
    int h = img->height;
    
    /* Create artifacts at the horizontal seam (left-right edge) */
    int seam_width = (int)(w * 0.02f * params->intensity);
    
    for (int y = 0; y < h; y++) {
        if (fast_randf() > params->intensity * 0.5f) continue;
        
        for (int dx = 0; dx < seam_width; dx++) {
            /* Left edge */
            int x_left = dx;
            /* Right edge */
            int x_right = w - 1 - dx;
            
            int idx_left = y * w + x_left;
            int idx_right = y * w + x_right;
            
            /* Blend/corrupt the seam */
            uint8_t avg_r = (img->r[idx_left] + img->r[idx_right]) / 2;
            uint8_t avg_g = (img->g[idx_left] + img->g[idx_right]) / 2;
            uint8_t avg_b = (img->b[idx_left] + img->b[idx_right]) / 2;
            
            img->r[idx_left] = avg_r;
            img->g[idx_left] = avg_g;
            img->b[idx_left] = avg_b;
            
            img->r[idx_right] = avg_r;
            img->g[idx_right] = avg_g;
            img->b[idx_right] = avg_b;
        }
    }
}

/* Main ISP + Glitch Pipeline */
void process_isp_glitch(ImageBuffer *img, GlitchParams *params) {
    printf("Processing ISP pipeline with glitch intensity: %.2f\n", params->intensity);
    
    rand_state = params->seed;
    
    /* ISP Stages */
    printf("  [1/3] Applying gamma correction...\n");
    apply_gamma(img);
    
    printf("  [2/3] Applying noise filter with glitches...\n");
    apply_noise_filter(img, params->intensity);
    
    printf("  [3/3] Applying CFA glitches...\n");
    apply_cfa_glitch(img, params->intensity);
    
    /* Equirectangular-specific glitch effects */
    printf("Applying equirectangular glitch effects:\n");
    
    if (params->enable_chromatic_shift) {
        printf("  [G1] Chromatic shift...\n");
        glitch_chromatic_shift(img, params);
    }
    
    if (params->enable_sensor_noise) {
        printf("  [G2] Sensor noise bands...\n");
        glitch_sensor_noise(img, params);
    }
    
    if (params->enable_latitude_bands) {
        printf("  [G3] Latitude band shifts...\n");
        glitch_latitude_bands(img, params);
    }
    
    if (params->enable_pole_distort) {
        printf("  [G4] Pole distortion...\n");
        glitch_pole_distortion(img, params);
    }
    
    if (params->enable_equirect_wrap) {
        printf("  [G5] Edge wrap artifacts...\n");
        glitch_edge_wrap(img, params);
    }
    
    printf("Glitch processing complete!\n");
}

void print_usage(const char *prog) {
    printf("OMAP3 ISP Simulator with Gear360 Equirectangular Glitch Effects\n\n");
    printf("Usage: %s [options] <input.ppm> <output.ppm>\n\n", prog);
    printf("Options:\n");
    printf("  -i, --intensity <0.0-1.0>    Glitch intensity (default: 0.5)\n");
    printf("  -c, --chromatic              Enable chromatic shift\n");
    printf("  -n, --noise                  Enable sensor noise bands\n");
    printf("  -l, --latitude               Enable latitude band shifts\n");
    printf("  -p, --poles                  Enable pole distortion\n");
    printf("  -w, --wrap                   Enable edge wrap artifacts\n");
    printf("  -a, --all                    Enable all glitch effects\n");
    printf("  -s, --seed <N>               Random seed (default: time-based)\n");
    printf("  -h, --help                   Show this help\n\n");
    printf("Example:\n");
    printf("  %s -i 0.7 -a input.ppm glitched.ppm\n\n", prog);
    printf("Note: Input must be in PPM P6 format.\n");
    printf("      Convert with: convert image.jpg image.ppm\n");
}

int main(int argc, char **argv) {
    if (argc < 3) {
        print_usage(argv[0]);
        return 1;
    }
    
    /* Default parameters */
    GlitchParams params = {
        .intensity = 0.5f,
        .enable_chromatic_shift = 0,
        .enable_sensor_noise = 0,
        .enable_equirect_wrap = 0,
        .enable_latitude_bands = 0,
        .enable_pole_distort = 0,
        .seed = (unsigned int)time(NULL)
    };
    
    const char *input_file = NULL;
    const char *output_file = NULL;
    
    /* Parse arguments */
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-i") == 0 || strcmp(argv[i], "--intensity") == 0) {
            if (i + 1 < argc) {
                params.intensity = atof(argv[++i]);
                if (params.intensity < 0.0f) params.intensity = 0.0f;
                if (params.intensity > 1.0f) params.intensity = 1.0f;
            }
        } else if (strcmp(argv[i], "-c") == 0 || strcmp(argv[i], "--chromatic") == 0) {
            params.enable_chromatic_shift = 1;
        } else if (strcmp(argv[i], "-n") == 0 || strcmp(argv[i], "--noise") == 0) {
            params.enable_sensor_noise = 1;
        } else if (strcmp(argv[i], "-l") == 0 || strcmp(argv[i], "--latitude") == 0) {
            params.enable_latitude_bands = 1;
        } else if (strcmp(argv[i], "-p") == 0 || strcmp(argv[i], "--poles") == 0) {
            params.enable_pole_distort = 1;
        } else if (strcmp(argv[i], "-w") == 0 || strcmp(argv[i], "--wrap") == 0) {
            params.enable_equirect_wrap = 1;
        } else if (strcmp(argv[i], "-a") == 0 || strcmp(argv[i], "--all") == 0) {
            params.enable_chromatic_shift = 1;
            params.enable_sensor_noise = 1;
            params.enable_equirect_wrap = 1;
            params.enable_latitude_bands = 1;
            params.enable_pole_distort = 1;
        } else if (strcmp(argv[i], "-s") == 0 || strcmp(argv[i], "--seed") == 0) {
            if (i + 1 < argc) {
                params.seed = (unsigned int)atoi(argv[++i]);
            }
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
    
    printf("=== OMAP3 ISP Gear360 Glitch Simulator ===\n");
    printf("Input:  %s\n", input_file);
    printf("Output: %s\n", output_file);
    printf("Seed:   %u\n\n", params.seed);
    
    /* Load image */
    ImageBuffer *img = load_ppm(input_file);
    if (!img) {
        return 1;
    }
    
    /* Process */
    process_isp_glitch(img, &params);
    
    /* Save */
    save_ppm(output_file, img);
    
    /* Cleanup */
    free_image(img);
    
    printf("\nDone! View your glitched 360 image in: %s\n", output_file);
    return 0;
}
