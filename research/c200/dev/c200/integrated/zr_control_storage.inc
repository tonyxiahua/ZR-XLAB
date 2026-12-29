// Shared controller ownership and buffer checks. Include inside an anonymous namespace.
constexpr bool available(const zr_control *c, zr_activity mode) {
    return c && c->activity == mode && c->generation != UINT64_MAX;
}
constexpr bool owns(const zr_control *c, zr_activity mode, uint64_t id) {
    return c && id && c->activity == mode && c->generation == id;
}

struct span {
    uintptr_t start, bytes, alignment;
};
constexpr bool valid(const span &s) {
    return s.start && s.bytes && s.alignment && !(s.start % s.alignment) && s.bytes <= UINTPTR_MAX - s.start;
}
template <unsigned N> constexpr bool disjoint(const span (&buffers)[N]) {
    for (unsigned i = 0; i < N; ++i) {
        const auto &a = buffers[i];
        if (!valid(a)) return false;
        for (unsigned j = 0; j < i; ++j) {
            const auto &b = buffers[j];
            if (a.start < b.start + b.bytes && b.start < a.start + a.bytes) return false;
        }
    }
    return true;
}
template <typename T> span region(const T *data, unsigned n) {
    return {reinterpret_cast<uintptr_t>(data), sizeof(T) * n, alignof(T)};
}
