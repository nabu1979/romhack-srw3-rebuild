#include "visual_wait_survey.h"
#include <cerrno>
#include <cstdlib>
#define CHECK(x) do { if(!(x))std::abort(); } while(false)
int main(){
 unsetenv("PSX_SRW_VISUAL_WAIT_SURVEY");setenv("PSX_SRW_VISUAL_SCOPE_AUDIT","1",1);
 srw_visual_wait_survey_boundary(1);srw_visual_wait_survey_count(0);srw_visual_wait_survey_boundary(0);srw_visual_wait_survey_finish(1);
 setenv("PSX_SRW_VISUAL_WAIT_SURVEY","1",1);errno=71;
 srw_visual_wait_survey_boundary(1);CHECK(errno==71);
 for(unsigned i=0;i<5;++i)srw_visual_wait_survey_count(i);
 CHECK(errno==71);srw_visual_wait_survey_boundary(0);CHECK(errno==71);
 srw_visual_wait_survey_finish(1);CHECK(errno==71);srw_visual_wait_survey_finish(1);
 srw_visual_wait_survey_boundary(1);srw_visual_wait_survey_count(0);srw_visual_wait_survey_boundary(0);srw_visual_wait_survey_finish(0);
}
