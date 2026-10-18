#ifndef SRW_VISUAL_WAIT_SURVEY_H
#define SRW_VISUAL_WAIT_SURVEY_H
#ifdef __cplusplus
extern "C" {
#endif
enum SrwWaitSurveyCategory {
    SRW_WAIT_SURVEY_ENTRY = 0,
    SRW_WAIT_SURVEY_NEGATIVE = 1,
    SRW_WAIT_SURVEY_FLAG_CALL = 2,
    SRW_WAIT_SURVEY_LCF_RETRY = 3,
    SRW_WAIT_SURVEY_TIMER_RETRY = 4
};
void srw_visual_wait_survey_count(unsigned category);
void srw_visual_wait_survey_boundary(int active);
void srw_visual_wait_survey_finish(int normal_end);
#ifdef __cplusplus
}
#endif
#endif
