#pragma once
#include "../../visual-skip-semantic-tasks-v1/task_guard.hpp"
namespace srw_tasks_v1 {
inline Result qualify_entry(const Reader&) noexcept {return {Reject::unreadable};}
}
