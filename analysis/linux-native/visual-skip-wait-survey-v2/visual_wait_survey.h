#ifndef SRW_VISUAL_WAIT_SURVEY_H
#define SRW_VISUAL_WAIT_SURVEY_H
#ifdef __cplusplus
extern "C" {
#endif
enum SrwWaitSurveyCategory {
    SRW_WAIT_SURVEY_CD_RETRY_A = 0,
    SRW_WAIT_SURVEY_CD_RETRY_B = 1,
    SRW_WAIT_SURVEY_CD_RETRY_C = 2,
    SRW_WAIT_SURVEY_DMA_RETRY = 3,
    SRW_WAIT_SURVEY_GPU_TIMEOUT = 4
};
void srw_visual_wait_survey_count(unsigned category);
void srw_visual_wait_survey_boundary(int active);
void srw_visual_wait_survey_finish(int normal_end);
#ifdef __cplusplus
}
#endif
#endif
