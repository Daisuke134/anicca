#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <llama.h>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
static uint32_t number() {
  uint32_t k;
  if (!cin.read((char *)&k, 4))
    throw runtime_error("truncated input");
  return k;
}
static string field() {
  auto len = number();
  if (!len || len > 100000)
    throw runtime_error("size");
  string s(len, ' ');
  if (!cin.read(s.data(), len))
    throw runtime_error("truncated field");
  return s;
}
int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  llama_backend_init();
  auto mp = llama_model_default_params();
  mp.n_gpu_layers = 99;
  auto m = llama_model_load_from_file(argv[1], mp);
  if (!m)
    return 3;
  auto lora = llama_adapter_lora_init(m, argv[2]);
  if (!lora)
    return 4;
  auto vocab = llama_model_get_vocab(m);
  auto tokens = [&](const string &text, bool special) {
    vector<llama_token> ids(text.size() + 8);
    int n = llama_tokenize(vocab, text.c_str(), text.size(), ids.data(),
                           ids.size(), false, special);
    if (n <= 0)
      throw runtime_error("tokenization");
    ids.resize(n);
    return ids;
  };
  auto p = llama_context_default_params();
  p.n_ctx = 2048;
  p.n_batch = 2048;
  p.n_ubatch = 512;
  auto ctx = llama_init_from_model(m, p);
  if (!ctx)
    return 5;
  cout << setprecision(16);
  float scale = 1.0;
  while (cin.peek() != EOF) {
    uint32_t id = number();
    auto ids = tokens(field(), true);
    if (ids.size() > 2048)
      return 6;
    auto y = tokens("Y", false), n = tokens("N", false);
    if (y.size() != 1 || n.size() != 1 || y[0] == n[0])
      return 11;
    for (int arm = 0; arm < 2; arm++) {
      llama_memory_clear(llama_get_memory(ctx), true);
      if (llama_set_adapters_lora(ctx, &lora, arm, &scale) != 0)
        return 7;
      if (llama_decode(ctx, llama_batch_get_one(ids.data(), ids.size())) != 0)
        return 8;
      auto logits = llama_get_logits_ith(ctx, -1);
      if (!logits)
        return 9;
      double diff = double(logits[n[0]]) - double(logits[y[0]]);
      if (!isfinite(diff))
        return 10;
      double yes = 1.0 / (1.0 + exp(diff));
      cout << id << " " << arm << " " << ids.size() << " " << yes << " " << 1.0-yes << endl;
    }
  }
  llama_free(ctx);
  llama_model_free(m);
  llama_backend_free();
}
