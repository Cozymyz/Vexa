// GENERATED_CONTENT_START:component_header
// Automatically generated Vue component - Cloting.vue
// Generation time: 2026-11-30 21:27:52
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// modules: [{'extent': 'component', 'fields': {'menId': 'number'}, 'name': 'Men', 'singular': 'Man', 'fetch_action': 'fetchMan', 'skip_if_exists': False}, {'extent': 'component', 'fields': {'womenaId': 'number'}, 'name': 'Women', 'singular': 'Woman', 'fetch_action': 'fetchWoman', 'skip_if_exists': False}, {'extent': 'component', 'fields': {'babiesId': 'number'}, 'name': 'Babies', 'singular': 'Baby', 'fetch_action': 'fetchBaby', 'skip_if_exists': False}]
// GENERATED_CONTENT_END:component_header

<template>
    <el-drawer
        :model-value="internalVisible"
        title="Menu"
        direction="ltr"
        :with-header="false"
        :before-close="handleBeforeClose"
        @update:model-value="handleDrawerChange"
    >
        <el-menu
            text-color="#000"
            active-text-color="#409EFF"
            unique-opened
            router
        >
            
            <el-menu-item
                v-for="module in vuexModules"
                :key="module.name"
            >
                <span>{{ module.name }}</span>
            </el-menu-item>
            
        </el-menu>
    </el-drawer>
</template>

// GENERATED_CONTENT_START:module_config_export
<script lang="ts">
// Module configuration (exposed to vuexLazyLoad plugin)
export default {
  vuexModule: [
    
    {
        name: 'Men',
        extent: 'component'
    },
    
    {
        name: 'Women',
        extent: 'component'
    },
    
    {
        name: 'Babies',
        extent: 'component'
    }
    
  ]
}
</script>
// GENERATED_CONTENT_END:module_config_export

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useStore } from 'vuex'

// GENERATED_CONTENT_START:typescript_interfaces
// Defining Interface

interface Men {
    
    menId: number
    
}

interface Women {
    
    womenaId: number
    
}

interface Babies {
    
    babiesId: number
    
}

// GENERATED_CONTENT_END:typescript_interfaces

// GENERATED_CONTENT_START:vuex_modules_config
// Module configuration (defined in setup)
const vuexModules = [
    
    {
        name: 'Men',
        extent: 'component'
    },
    
    {
        name: 'Women',
        extent: 'component'
    },
    
    {
        name: 'Babies',
        extent: 'component'
    }
    
]
// GENERATED_CONTENT_END:vuex_modules_config

const emit = defineEmits(['update:visible', 'refresh'])
const store = useStore()
const props = defineProps({
    visible: {
        type: Boolean,
        required: true
    }
})

const internalVisible = ref(props.visible)
watch(() => props.visible, (newVal) => {
    internalVisible.value = newVal
})

// GENERATED_CONTENT_START:wait_for_module_function
// Generic function to wait for a module to load
const waitForModule = (moduleName: string, timeout = 2000) => {
    return new Promise<void>((resolve, reject) => {
        const checkInterval = 50 // check every 50ms
        let elapsed = 0

        const interval = setInterval(() => {
            if (store.hasModule(moduleName)) {
                clearInterval(interval)
                resolve()
            } else {
                elapsed += checkInterval
                if (elapsed >= timeout) {
                    clearInterval(interval)
                    reject(new Error(`Waiting for module timeout: ${moduleName}`))
                }
            }
        }, checkInterval)
    })
}
// GENERATED_CONTENT_END:wait_for_module_function

// GENERATED_CONTENT_START:module_fetch_functions
// Create fetch functions for each module

const fetchMan = async (skipIfExists = false) => {
    const moduleName = 'Men'
    // Skip existing modules
    if (store.hasModule(moduleName)) {
        if (skipIfExists) {
            return { success: true, skipped: true, reason: 'The module already exists' }
        }
    }
    try {
        await waitForModule(moduleName)
        await store.dispatch(`${moduleName}/fetchMan`)
    } catch (error) {
        console.error(`Error loading module ${moduleName}: ${error.message}`)
        throw error
    }
}

const fetchWoman = async (skipIfExists = false) => {
    const moduleName = 'Women'
    // Skip existing modules
    if (store.hasModule(moduleName)) {
        if (skipIfExists) {
            return { success: true, skipped: true, reason: 'The module already exists' }
        }
    }
    try {
        await waitForModule(moduleName)
        await store.dispatch(`${moduleName}/fetchWoman`)
    } catch (error) {
        console.error(`Error loading module ${moduleName}: ${error.message}`)
        throw error
    }
}

const fetchBaby = async (skipIfExists = false) => {
    const moduleName = 'Babies'
    // Skip existing modules
    if (store.hasModule(moduleName)) {
        if (skipIfExists) {
            return { success: true, skipped: true, reason: 'The module already exists' }
        }
    }
    try {
        await waitForModule(moduleName)
        await store.dispatch(`${moduleName}/fetchBaby`)
    } catch (error) {
        console.error(`Error loading module ${moduleName}: ${error.message}`)
        throw error
    }
}

// GENERATED_CONTENT_END:module_fetch_functions

// GENERATED_CONTENT_START:onmounted_hook
// Load all module data on mount
onMounted(() => {
    fetchAllModules()
})
// GENERATED_CONTENT_END:onmounted_hook

// GENERATED_CONTENT_START:fetch_all_function
// Get all module data in parallel
const fetchAllModules = async () => {
    try {
        await Promise.all([
            
            fetchMan(),
            
            fetchWoman(),
            
            fetchBaby()
            
        ])
        console.log('All modules data loaded successfully')
    } catch (error) {
        console.error('Error loading one or more modules:', error)
    }
}
// GENERATED_CONTENT_END:fetch_all_function

const handleDrawerChange = (newValue: boolean) => {
    internalVisible.value = newValue
    emit('update:visible', newValue)
}

const handleBeforeClose = (done: () => void) => {
    done()
    internalVisible.value = false
    emit('update:visible', false)
}

</script>