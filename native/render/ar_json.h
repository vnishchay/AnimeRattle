#ifndef AR_JSON_H
#define AR_JSON_H

#include <stdlib.h>
#include <string.h>

#define AR_JSON_MAX_DEPTH 512

typedef enum ar_json_type {
    AR_JSON_NULL = 0,
    AR_JSON_BOOL,
    AR_JSON_NUMBER,
    AR_JSON_STRING,
    AR_JSON_ARRAY,
    AR_JSON_OBJECT
} ar_json_type;

typedef struct ar_json ar_json;

struct ar_json {
    ar_json_type type;
    union {
        int boolean;
        double number;
        char *string;
        struct {
            ar_json **items;
            size_t len;
            size_t cap;
        } array;
        struct {
            char **keys;
            ar_json **values;
            size_t len;
            size_t cap;
        } object;
    } u;
};

typedef struct ar_json_parser {
    const char *p;
    int depth;
} ar_json_parser;

static inline void ar_json_free(ar_json *v);

static inline ar_json *ar_json_alloc(ar_json_type type) {
    ar_json *v = (ar_json *)calloc(1, sizeof(ar_json));
    if (v) v->type = type;
    return v;
}

static inline void ar_json_skip_ws(ar_json_parser *ps) {
    while (*ps->p == ' ' || *ps->p == '\t' || *ps->p == '\n' || *ps->p == '\r') {
        ps->p++;
    }
}

static inline int ar_json_is_digit(char c) {
    return c >= '0' && c <= '9';
}

static inline int ar_json_hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static inline int ar_json_append_byte(char **buf, size_t *len, size_t *cap, char byte) {
    if (*len + 2 > *cap) {
        size_t ncap = *cap ? *cap * 2 : 16;
        while (ncap < *len + 2) ncap *= 2;
        char *nb = (char *)realloc(*buf, ncap);
        if (!nb) return 0;
        *buf = nb;
        *cap = ncap;
    }
    (*buf)[(*len)++] = byte;
    return 1;
}

static inline int ar_json_append_utf8(char **buf, size_t *len, size_t *cap,
                                      unsigned int cp) {
    if (cp <= 0x7Fu) {
        return ar_json_append_byte(buf, len, cap, (char)cp);
    }
    if (cp <= 0x7FFu) {
        return ar_json_append_byte(buf, len, cap, (char)(0xC0u | (cp >> 6))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | (cp & 0x3Fu)));
    }
    if (cp <= 0xFFFFu) {
        return ar_json_append_byte(buf, len, cap, (char)(0xE0u | (cp >> 12))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | ((cp >> 6) & 0x3Fu))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | (cp & 0x3Fu)));
    }
    if (cp <= 0x10FFFFu) {
        return ar_json_append_byte(buf, len, cap, (char)(0xF0u | (cp >> 18))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | ((cp >> 12) & 0x3Fu))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | ((cp >> 6) & 0x3Fu))) &&
               ar_json_append_byte(buf, len, cap, (char)(0x80u | (cp & 0x3Fu)));
    }
    return 0;
}

static inline char *ar_json_parse_raw_string(ar_json_parser *ps) {
    if (*ps->p != '"') return NULL;
    ps->p++;

    char *buf = (char *)malloc(16);
    if (!buf) return NULL;
    size_t len = 0;
    size_t cap = 16;

    for (;;) {
        char c = *ps->p;
        if (c == '\0') {
            free(buf);
            return NULL;
        }
        if (c == '"') {
            ps->p++;
            buf[len] = '\0';
            return buf;
        }
        if ((unsigned char)c < 0x20u) {
            free(buf);
            return NULL;
        }
        if (c == '\\') {
            ps->p++;
            char e = *ps->p;
            if (e == '\0') {
                free(buf);
                return NULL;
            }
            ps->p++;
            char out = 0;
            switch (e) {
                case '"': out = '"'; break;
                case '\\': out = '\\'; break;
                case '/': out = '/'; break;
                case 'b': out = '\b'; break;
                case 'f': out = '\f'; break;
                case 'n': out = '\n'; break;
                case 'r': out = '\r'; break;
                case 't': out = '\t'; break;
                case 'u': {
                    unsigned int cp = 0;
                    for (int i = 0; i < 4; ++i) {
                        int hv = ar_json_hex_val(*ps->p);
                        if (hv < 0) {
                            free(buf);
                            return NULL;
                        }
                        cp = (cp << 4) | (unsigned int)hv;
                        ps->p++;
                    }
                    if (cp >= 0xD800u && cp <= 0xDBFFu) {
                        if (ps->p[0] == '\\' && ps->p[1] == 'u') {
                            const char *save = ps->p;
                            ps->p += 2;
                            unsigned int lo = 0;
                            int ok = 1;
                            for (int i = 0; i < 4; ++i) {
                                int hv = ar_json_hex_val(*ps->p);
                                if (hv < 0) {
                                    ok = 0;
                                    break;
                                }
                                lo = (lo << 4) | (unsigned int)hv;
                                ps->p++;
                            }
                            if (ok && lo >= 0xDC00u && lo <= 0xDFFFu) {
                                cp = 0x10000u + ((cp - 0xD800u) << 10) + (lo - 0xDC00u);
                            } else {
                                ps->p = save;
                                cp = 0xFFFDu;
                            }
                        } else {
                            cp = 0xFFFDu;
                        }
                    } else if (cp >= 0xDC00u && cp <= 0xDFFFu) {
                        cp = 0xFFFDu;
                    }
                    if (!ar_json_append_utf8(&buf, &len, &cap, cp)) {
                        free(buf);
                        return NULL;
                    }
                    continue;
                }
                default:
                    free(buf);
                    return NULL;
            }
            if (!ar_json_append_byte(&buf, &len, &cap, out)) {
                free(buf);
                return NULL;
            }
        } else {
            if (!ar_json_append_byte(&buf, &len, &cap, c)) {
                free(buf);
                return NULL;
            }
            ps->p++;
        }
    }
}

static inline int ar_json_parse_number(ar_json_parser *ps, double *out) {
    const char *s = ps->p;
    if (*s == '-') s++;
    if (*s == '0') {
        s++;
    } else if (*s >= '1' && *s <= '9') {
        while (ar_json_is_digit(*s)) s++;
    } else {
        return 0;
    }
    if (*s == '.') {
        s++;
        if (!ar_json_is_digit(*s)) return 0;
        while (ar_json_is_digit(*s)) s++;
    }
    if (*s == 'e' || *s == 'E') {
        s++;
        if (*s == '+' || *s == '-') s++;
        if (!ar_json_is_digit(*s)) return 0;
        while (ar_json_is_digit(*s)) s++;
    }
    char *end = NULL;
    double v = strtod(ps->p, &end);
    if (end != s) return 0;
    *out = v;
    ps->p = s;
    return 1;
}

static inline ar_json *ar_json_parse_value(ar_json_parser *ps);
static inline ar_json *ar_json_parse_array(ar_json_parser *ps);
static inline ar_json *ar_json_parse_object(ar_json_parser *ps);

static inline ar_json *ar_json_parse_array(ar_json_parser *ps) {
    ps->p++; /* consume '[' */
    ar_json *arr = ar_json_alloc(AR_JSON_ARRAY);
    if (!arr) return NULL;

    ar_json_skip_ws(ps);
    if (*ps->p == ']') {
        ps->p++;
        return arr;
    }

    for (;;) {
        ar_json_skip_ws(ps);
        ar_json *item = ar_json_parse_value(ps);
        if (!item) {
            ar_json_free(arr);
            return NULL;
        }
        if (arr->u.array.len == arr->u.array.cap) {
            size_t ncap = arr->u.array.cap ? arr->u.array.cap * 2 : 8;
            ar_json **ni = (ar_json **)realloc(arr->u.array.items,
                                               ncap * sizeof(ar_json *));
            if (!ni) {
                ar_json_free(item);
                ar_json_free(arr);
                return NULL;
            }
            arr->u.array.items = ni;
            arr->u.array.cap = ncap;
        }
        arr->u.array.items[arr->u.array.len++] = item;

        ar_json_skip_ws(ps);
        if (*ps->p == ',') {
            ps->p++;
            continue;
        }
        if (*ps->p == ']') {
            ps->p++;
            return arr;
        }
        ar_json_free(arr);
        return NULL;
    }
}

static inline ar_json *ar_json_parse_object(ar_json_parser *ps) {
    ps->p++; /* consume '{' */
    ar_json *obj = ar_json_alloc(AR_JSON_OBJECT);
    if (!obj) return NULL;

    ar_json_skip_ws(ps);
    if (*ps->p == '}') {
        ps->p++;
        return obj;
    }

    for (;;) {
        ar_json_skip_ws(ps);
        char *key = ar_json_parse_raw_string(ps);
        if (!key) {
            ar_json_free(obj);
            return NULL;
        }
        ar_json_skip_ws(ps);
        if (*ps->p != ':') {
            free(key);
            ar_json_free(obj);
            return NULL;
        }
        ps->p++;
        ar_json_skip_ws(ps);

        ar_json *val = ar_json_parse_value(ps);
        if (!val) {
            free(key);
            ar_json_free(obj);
            return NULL;
        }

        if (obj->u.object.len == obj->u.object.cap) {
            size_t ncap = obj->u.object.cap ? obj->u.object.cap * 2 : 8;
            char **nk = (char **)realloc(obj->u.object.keys, ncap * sizeof(char *));
            if (!nk) {
                free(key);
                ar_json_free(val);
                ar_json_free(obj);
                return NULL;
            }
            obj->u.object.keys = nk;
            ar_json **nv = (ar_json **)realloc(obj->u.object.values,
                                               ncap * sizeof(ar_json *));
            if (!nv) {
                free(key);
                ar_json_free(val);
                ar_json_free(obj);
                return NULL;
            }
            obj->u.object.values = nv;
            obj->u.object.cap = ncap;
        }
        obj->u.object.keys[obj->u.object.len] = key;
        obj->u.object.values[obj->u.object.len] = val;
        obj->u.object.len++;

        ar_json_skip_ws(ps);
        if (*ps->p == ',') {
            ps->p++;
            continue;
        }
        if (*ps->p == '}') {
            ps->p++;
            return obj;
        }
        ar_json_free(obj);
        return NULL;
    }
}

static inline ar_json *ar_json_parse_value(ar_json_parser *ps) {
    ar_json_skip_ws(ps);
    char c = *ps->p;

    if (c == '{' || c == '[') {
        if (ps->depth >= AR_JSON_MAX_DEPTH) return NULL;
        ps->depth++;
        ar_json *v = (c == '{') ? ar_json_parse_object(ps) : ar_json_parse_array(ps);
        ps->depth--;
        return v;
    }
    if (c == '"') {
        char *s = ar_json_parse_raw_string(ps);
        if (!s) return NULL;
        ar_json *v = ar_json_alloc(AR_JSON_STRING);
        if (!v) {
            free(s);
            return NULL;
        }
        v->u.string = s;
        return v;
    }
    if (c == '-' || ar_json_is_digit(c)) {
        double num = 0.0;
        if (!ar_json_parse_number(ps, &num)) return NULL;
        ar_json *v = ar_json_alloc(AR_JSON_NUMBER);
        if (!v) return NULL;
        v->u.number = num;
        return v;
    }
    if (strncmp(ps->p, "true", 4) == 0) {
        ps->p += 4;
        ar_json *v = ar_json_alloc(AR_JSON_BOOL);
        if (!v) return NULL;
        v->u.boolean = 1;
        return v;
    }
    if (strncmp(ps->p, "false", 5) == 0) {
        ps->p += 5;
        ar_json *v = ar_json_alloc(AR_JSON_BOOL);
        if (!v) return NULL;
        v->u.boolean = 0;
        return v;
    }
    if (strncmp(ps->p, "null", 4) == 0) {
        ps->p += 4;
        return ar_json_alloc(AR_JSON_NULL);
    }
    return NULL;
}

static inline void ar_json_free(ar_json *v) {
    if (!v) return;
    switch (v->type) {
        case AR_JSON_STRING:
            free(v->u.string);
            break;
        case AR_JSON_ARRAY:
            for (size_t i = 0; i < v->u.array.len; ++i) {
                ar_json_free(v->u.array.items[i]);
            }
            free(v->u.array.items);
            break;
        case AR_JSON_OBJECT:
            for (size_t i = 0; i < v->u.object.len; ++i) {
                free(v->u.object.keys[i]);
                ar_json_free(v->u.object.values[i]);
            }
            free(v->u.object.keys);
            free(v->u.object.values);
            break;
        default:
            break;
    }
    free(v);
}

static inline ar_json *ar_json_parse(const char *text) {
    if (!text) return NULL;
    ar_json_parser ps;
    ps.p = text;
    ps.depth = 0;
    ar_json_skip_ws(&ps);
    ar_json *root = ar_json_parse_value(&ps);
    if (!root) return NULL;
    ar_json_skip_ws(&ps);
    if (*ps.p != '\0') {
        ar_json_free(root);
        return NULL;
    }
    return root;
}

static inline const ar_json *ar_json_get(const ar_json *obj, const char *key) {
    if (!obj || obj->type != AR_JSON_OBJECT || !key) return NULL;
    for (size_t i = 0; i < obj->u.object.len; ++i) {
        if (strcmp(obj->u.object.keys[i], key) == 0) {
            return obj->u.object.values[i];
        }
    }
    return NULL;
}

static inline size_t ar_json_array_len(const ar_json *arr) {
    if (!arr || arr->type != AR_JSON_ARRAY) return 0;
    return arr->u.array.len;
}

static inline const ar_json *ar_json_array_get(const ar_json *arr, size_t index) {
    if (!arr || arr->type != AR_JSON_ARRAY || index >= arr->u.array.len) return NULL;
    return arr->u.array.items[index];
}

static inline double ar_json_as_double(const ar_json *v, double fallback) {
    if (!v || v->type != AR_JSON_NUMBER) return fallback;
    return v->u.number;
}

static inline const char *ar_json_as_string(const ar_json *v, const char *fallback) {
    if (!v || v->type != AR_JSON_STRING) return fallback;
    return v->u.string;
}

static inline int ar_json_as_bool(const ar_json *v, int fallback) {
    if (!v || v->type != AR_JSON_BOOL) return fallback;
    return v->u.boolean;
}

#endif /* AR_JSON_H */
