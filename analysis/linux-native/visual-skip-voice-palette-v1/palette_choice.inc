// Process-lifetime choice; install and ownership checks use the same arrays.
bool palette4_requested() noexcept {
 static const bool value=[](){
  const int saved=errno;const auto* p=std::getenv("PSX_SRW_SEMANTIC_PALETTE4");
  const bool requested=p&&std::strcmp(p,"fixture-v1")==0;errno=saved;return requested;
 }();
 return value;
}
const std::array<std::uint8_t,280>& selected_first() noexcept {
 return palette4_requested()?srw::semantic_skip::palette4::kFirst:a::kReplacementMain154;
}
const std::array<std::uint8_t,322>& selected_second() noexcept {
 return palette4_requested()?srw::semantic_skip::palette4::kSecond:a::kReplacementMain57;
}
void palette4_installed_notice() noexcept {
 const int saved=errno;
 if(palette4_requested()){
  std::fprintf(stderr,"[srw-semantic-palette4] installed=1\n");std::fflush(stderr);
 }
 errno=saved;
}
