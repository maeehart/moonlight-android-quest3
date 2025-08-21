package com.limelight.binding.video;

import android.os.Process;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;

public class CpuOptimizer {
    private static final String TAG = "CpuOptimizer";
    
    /**
     * Attempt to set CPU affinity to big cores for better performance
     */
    public static void optimizeCurrentThread() {
        try {
            // Set thread priority first
            Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_DISPLAY);
            
            // Try to set CPU affinity to big cores (cores 4-7 on many SoCs)
            setCpuAffinity();
            
        } catch (Exception e) {
            // Silently ignore if optimization fails - it's not critical
        }
    }
    
    private static void setCpuAffinity() {
        try {
            int pid = Process.myPid();
            int tid = Process.myTid();
            
            // Try to identify big cores by checking CPU frequencies
            String bigCoresMask = getBigCoresMask();
            if (bigCoresMask != null) {
                // Set CPU affinity for current thread
                File affinityFile = new File("/proc/" + pid + "/task/" + tid + "/cpuset/cpus");
                if (affinityFile.exists() && affinityFile.canWrite()) {
                    try (FileWriter writer = new FileWriter(affinityFile)) {
                        writer.write(bigCoresMask);
                    }
                }
            }
        } catch (Exception e) {
            // Ignore failures - this is best-effort optimization
        }
    }
    
    private static String getBigCoresMask() {
        try {
            // Most modern SoCs have big cores at higher indices
            // For Snapdragon XR2 Gen 2 (Quest 3), big cores are typically 4-7
            int maxCpu = getMaxCpuIndex();
            if (maxCpu >= 7) {
                return "4-7"; // Cores 4,5,6,7 (big cores)
            } else if (maxCpu >= 3) {
                return "2-3"; // Fallback for quad-core
            }
        } catch (Exception e) {
            // Ignore
        }
        return null;
    }
    
    private static int getMaxCpuIndex() {
        int maxCpu = 0;
        for (int i = 0; i < 16; i++) {
            File cpuFile = new File("/sys/devices/system/cpu/cpu" + i);
            if (cpuFile.exists()) {
                maxCpu = i;
            } else {
                break;
            }
        }
        return maxCpu;
    }
    
    /**
     * Try to set CPU governor to performance mode for better decode performance
     */
    public static void setPerformanceMode() {
        try {
            // This usually requires root, but we can try
            for (int i = 0; i < 8; i++) {
                File governorFile = new File("/sys/devices/system/cpu/cpu" + i + "/cpufreq/scaling_governor");
                if (governorFile.exists() && governorFile.canWrite()) {
                    try (FileWriter writer = new FileWriter(governorFile)) {
                        writer.write("performance");
                    }
                }
            }
        } catch (Exception e) {
            // Expected to fail on non-root devices
        }
    }
}
