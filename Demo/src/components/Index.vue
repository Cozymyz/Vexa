<template>
	<div class="app-container">
		<el-container>
			<el-main>
				<router-view></router-view>

				<el-header>Amason Demo</el-header>

				<el-row :gutter="30">

					<el-col :span="6">
						<div class="vuecomponent grid-content ep-bg-purple" @click="openDrawer1">
							<span style="margin: auto;">Books</span>
						</div>
					</el-col>

					<el-col :span="6">
						<div class="vuecomponent grid-content ep-bg-purple" @click="openDrawer2">
							<span style="margin: auto;">Fruits</span>
						</div>
					</el-col>

					<el-col :span="6">
						<div class="vuecomponent grid-content ep-bg-purple" @click="openDrawer3">
							<span style="margin: auto;">Drinks</span>
						</div>
					</el-col>

					<el-col :span="6">
						<div class="vuecomponent grid-content ep-bg-purple" @click="openDrawer4">
							<span style="margin: auto;">Cloting</span>
						</div>
					</el-col>

				</el-row>

				<!-- Dynamically loading components -->

				<component
					:is="Books"
					v-if="drawer1"
					v-model:visible="drawer1"
					:ref="Books"
				/>

				<component
					:is="Fruits"
					v-if="drawer2"
					v-model:visible="drawer2"
					:ref="Fruits"
				/>

				<component
					:is="Drinks"
					v-if="drawer3"
					v-model:visible="drawer3"
					:ref="Drinks"
				/>

				<component
					:is="Cloting"
					v-if="drawer4"
					v-model:visible="drawer4"
					:ref="Cloting"
				/>

			</el-main>
		</el-container>
	</div>
</template>

<script setup lang="ts">
import { ref, defineAsyncComponent } from 'vue'


const drawer1 = ref(false)
const Books = ref(null)


const drawer2 = ref(false)
const Fruits = ref(null)


const drawer3 = ref(false)
const Drinks = ref(null)


const drawer4 = ref(false)
const Cloting = ref(null)



const openDrawer1 = async () => {
  drawer1.value = true
  if (!Books.value) {
    Books.value = defineAsyncComponent(() => 
      import('@/components/Books.vue')
    )
  }
}


const openDrawer2 = async () => {
  drawer2.value = true
  if (!Fruits.value) {
    Fruits.value = defineAsyncComponent(() => 
      import('@/components/Fruits.vue')
    )
  }
}


const openDrawer3 = async () => {
  drawer3.value = true
  if (!Drinks.value) {
    Drinks.value = defineAsyncComponent(() => 
      import('@/components/Drinks.vue')
    )
  }
}


const openDrawer4 = async () => {
  drawer4.value = true
  if (!Cloting.value) {
    Cloting.value = defineAsyncComponent(() => 
      import('@/components/Cloting.vue')
    )
  }
}


</script>

<style>
	.el-main{
		padding: 0 20px 0 20px;
		height: 100%;
	}
	.el-header{
		height: 12%;
		background-color: #2d3a4b;
		font-size: x-large;
		color: #fff;
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.app-container{
		height: 100%;
		overflow: hidden;
	}
	.el-container{
		height: 100%;
	}
	.el-row {
		height: 35%;
		margin-top: 10%;
	}
	.el-row:last-child {
		margin-bottom: 0;
	}
	.el-col {
		border-radius: 4px;
	}

	.grid-content {
		border-radius: 4px;
		min-height: 36px;
	}

	.vuecomponent {
		height: 100%;
		margin: auto;
		box-shadow: var(--el-box-shadow-dark);
	}

	.vuecomponent>span {
		height: 50%;
		display: flex;
		align-items: flex-end;
		justify-content: center;
	}
</style>