    void admission_report(const AdmissionCounters& counters) noexcept override {
        static const bool audit=[](){const char* value=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");return value&&std::strcmp(value,"1")==0;}();
        if(!audit)return;
        std::fprintf(stderr,"[srw-visual-title]");
        for(unsigned i=0;i<admission_labels.size();++i)
            std::fprintf(stderr," %s=%llu",admission_labels[i],static_cast<unsigned long long>(counters.values[i]));
        std::fputc('\n',stderr);std::fflush(stderr);
    }
